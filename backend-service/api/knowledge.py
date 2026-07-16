"""
知识库管理接口 - 文档上传、列表、删除

本模块提供的接口：
=================
1. POST   /api/knowledge/upload     - 上传文档到知识库
2. GET    /api/knowledge/documents  - 获取已上传的文档列表
3. DELETE /api/knowledge/{doc_id}   - 删除文档及其向量数据

权限要求：
=========
所有接口都需要管理员权限（Depends(get_admin_user)）
因为知识库管理是敏感操作，普通用户不能随意修改
"""

import os
import shutil
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

# 导入数据库依赖和模型
from models.database import get_db
from models.knowledge import KnowledgeDoc

# 导入认证中间件（管理员权限）
from middleware.auth import get_admin_user
from models.user import User

# 导入文档处理模块
from core.document_loader import process_uploaded_file
from core.vectordb import get_vectordb

# 创建路由器
router = APIRouter(prefix="/api/knowledge", tags=["知识库管理"])


def ensure_upload_dir() -> str:
    """
    确保上传目录存在

    返回值:
        上传目录的绝对路径

    为什么需要这个函数？
    =================
    目录可能不存在（首次运行或被删除）
    os.makedirs(exist_ok=True) 只在不存在时创建，
    已存在时不报错，非常安全
    """
    upload_dir = "./data/uploads"

    # exist_ok=True：目录已存在不报错
    os.makedirs(upload_dir, exist_ok=True)

    return upload_dir


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    上传文档到知识库

    参数:
        file: 上传的文件（multipart/form-data 格式）

    完整流程：
    =========
    1. 验证文件类型是否支持
    2. 保存文件到服务器磁盘
    3. 在数据库记录文件信息
    4. 解析文件内容并分块
    5. 将分块存入向量数据库
    6. 更新处理状态为"完成"

    支持的格式：
    ==========
    .pdf  - PDF 文档（需要 PyPDF2）
    .txt  - 纯文本
    .md   - Markdown
    .docx - Word 文档（需要 python-docx）

    成功响应 (200):
        {
            "message": "上传成功",
            "document": {
                "id": 1,
                "filename": "产品手册.pdf",
                "chunk_count": 25,
                "status": "completed"
            }
        }

    错误响应:
        400 - 不支持的文件格式
        413 - 文件过大（超过50MB）
        500 - 解析失败
    """

    # ============================================================
    # 步骤1：验证文件类型
    # ============================================================
    allowed_extensions = {".pdf", ".txt", ".md", ".docx", ".markdown"}

    # 获取文件扩展名并转小写
    filename = file.filename or "unknown"
    file_ext = os.path.splitext(filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式。允许的格式: {', '.join(allowed_extensions)}",
        )

    # ============================================================
    # 步骤2：读取并保存文件
    # ============================================================

    # 读取上传的文件内容
    content = await file.read()

    # 检查文件大小（限制 50MB）
    max_size = 50 * 1024 * 1024  # 50MB
    if len(content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"文件过大，最大允许 {max_size // (1024*1024)}MB",
        )

    # 确保上传目录存在
    upload_dir = ensure_upload_dir()

    # 生成唯一文件名（避免同名覆盖）
    # 格式：时间戳_原始文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{filename}"
    file_path = os.path.join(upload_dir, safe_filename)

    # 写入文件
    with open(file_path, "wb") as f:
        f.write(content)

    file_type = file_ext.lstrip(".")

    # ============================================================
    # 步骤3：在数据库中记录文件信息
    # ============================================================
    knowledge_doc = KnowledgeDoc(
        filename=filename,
        file_path=file_path,
        file_size=len(content),
        file_type=file_type,
        status="pending",       # 待处理状态
        chunk_count=0,          # 还没分块
        uploaded_by=current_user.id,
    )

    db.add(knowledge_doc)
    await db.flush()
    await db.refresh(knowledge_doc)

    # ============================================================
    # 步骤4 & 5：解析文件 + 存入向量库
    # ============================================================
    try:
        # 更新状态为"处理中"
        knowledge_doc.status = "processing"
        await db.flush()

        # 调用文档处理模块：解析 + 分块
        documents = process_uploaded_file(file_path, filename, file_type)

        if not documents:
            raise ValueError("文档处理后没有产生有效内容")

        # 获取向量数据库实例
        vectordb = get_vectordb()

        # 将分块存入向量数据库
        # add_documents 会自动：
        # 1. 对每个分块的文本调用 Embedding 模型生成向量
        # 2. 将向量和元数据存入 ChromaDB
        vectordb.add_documents(documents)

        # 更新状态为"完成"
        knowledge_doc.status = "completed"
        knowledge_doc.chunk_count = len(documents)
        await db.flush()

        print(f"✅ 文档 [{filename}] 处理完成，共 {len(documents)} 个分块")

        return {
            "message": "上传成功",
            "document": {
                "id": knowledge_doc.id,
                "filename": knowledge_doc.filename,
                "file_type": knowledge_doc.file_type,
                "file_size": knowledge_doc.file_size,
                "chunk_count": knowledge_doc.chunk_count,
                "status": knowledge_doc.status,
            },
        }

    except Exception as e:
        # 更新状态为"失败"
        knowledge_doc.status = "failed"
        await db.flush()

        # 记录错误日志（生产环境应该用 logging 模块）
        print(f"❌ 文档处理失败: {str(e)}")

        raise HTTPException(
            status_code=500,
            detail=f"文档处理失败: {str(e)}",
        )


@router.get("/documents")
async def list_documents(
    page: int = Query(1, ge=1),           # 页码，最小值1
    page_size: int = Query(20, ge=1, le=100),  # 每页数量，1-100
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    获取已上传的文档列表（分页）

    参数:
        page: 页码（默认第1页）
        page_size: 每页数量（默认20条）

    返回值:
        {
            "items": [文档列表],
            "total": 总数,
            "page": 当前页,
            "page_size": 每页数量,
            "total_pages": 总页数
        }
    """
    # 查询总数
    count_result = await db.execute(
        select(KnowledgeDoc).order_by(KnowledgeDoc.created_at.desc())
    )
    all_docs = count_result.scalars().all()
    total = len(all_docs)

    # 计算分页偏移量
    offset = (page - 1) * page_size

    # 分页查询
    result = await db.execute(
        select(KnowledgeDoc)
        .order_by(KnowledgeDoc.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    documents = result.scalars().all()

    return {
        "items": [
            {
                "id": doc.id,
                "filename": doc.filename,
                "file_type": doc.file_type,
                "file_size": doc.file_size,
                "status": doc.status,
                "chunk_count": doc.chunk_count,
                "uploaded_by": doc.uploaded_by,
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
                "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
            }
            for doc in documents
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    删除文档及其向量数据

    参数:
        doc_id: 要删除的文档 ID

    流程：
    =====
    1. 从数据库查询文档记录
    2. 删除服务器上的文件
    3. 从向量数据库删除相关向量（按 metadata.source 过滤）
    4. 从关系数据库删除记录

    注意事项：
    =========
    向量数据库的删除是基于 metadata 过滤的，
    会删除所有 source 匹配的向量（即使有重复上传的同名文件）
    这是简化实现，生产环境建议使用 ChromaDB 的 document ID 精确删除
    """
    # 查询文档
    result = await db.execute(
        select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    try:
        # 删除物理文件（如果存在）
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
            print(f"🗑️ 已删除文件: {doc.file_path}")

        # 从向量数据库删除相关向量
        vectordb = get_vectordb()

        # ChromaDB 的 where 过滤语法
        # 删除所有来源为此文件的向量
        vectordb.delete(where={"source": doc.filename})

        print(f"🗑️ 已从向量库删除: {doc.filename} 相关向量")

        # 从关系数据库删除记录
        await db.execute(
            delete(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
        )
        await db.flush()

        return {"message": f"文档 [{doc.filename}] 已删除"}

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"删除失败: {str(e)}",
        )