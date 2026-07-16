"""
知识库文档模型 - knowledge_docs 表

这个表记录上传的原始文件信息（不是分块后的内容）
分块后的内容存储在 ChromaDB 向量数据库中

数据库表结构：
============
CREATE TABLE knowledge_docs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    filename        VARCHAR(255)  NOT NULL,
    file_path       VARCHAR(500)  NOT NULL,
    file_size       INTEGER       DEFAULT 0,
    file_type       VARCHAR(20),
    status          VARCHAR(20)   DEFAULT 'pending',
    chunk_count     INTEGER       DEFAULT 0,
    uploaded_by     INTEGER       REFERENCES users(id),
    created_at      DATETIME      DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME      DEFAULT CURRENT_TIMESTAMP
);

字段说明：
========
filename: 原始文件名（用户上传时显示的名称）
file_path: 文件在服务器上的存储路径
file_size: 文件大小（字节），用于展示和校验
file_type: 文件类型，决定使用哪种解析器
status: 处理状态，用于追踪文档处理进度
chunk_count: 分块数量，用于统计和调试
uploaded_by: 上传者 ID，关联到 users 表

状态流转：
========
pending → processing → completed
                    ↘ failed
"""

from sqlalchemy import String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, TimestampMixin


class KnowledgeDoc(Base, TimestampMixin):
    """
    知识库文档模型

    记录每个上传的文件元数据，
    实际的文本内容经过分块后存入向量数据库。
    """

    __tablename__ = "knowledge_docs"

    # 主键 ID
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # 原始文件名（保留用户上传时的名称）
    filename: Mapped[str] = mapped_column(
        String(255),           # 支持较长的文件名
        comment="原始文件名",
    )

    # 服务器存储路径（相对于 uploads 目录或绝对路径）
    file_path: Mapped[str] = mapped_column(
        String(500),           # 路径可能较长
        comment="存储路径",
    )

    # 文件大小（字节）
    file_size: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="文件大小(bytes)",
    )

    # 文件类型：决定解析方式
    # pdf → PyPDF2/pdfplumber
    # docx → python-docx
    # txt/md → 直接读取
    # 未来可扩展：xlsx、pptx 等
    file_type: Mapped[str] = mapped_column(
        String(20),
        comment="文件类型: pdf/docx/txt/md",
    )

    # 处理状态
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",     # 默认待处理
        comment="状态: pending/processing/completed/failed",
    )

    # 分块数量（处理完成后更新）
    chunk_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="分块数量",
    )

    # 上传者 ID（外键关联到 users 表）
    uploaded_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),  # 外键约束
        comment="上传者ID",
    )