"""
智能客服问答接口 - RAG 问答核心功能

本模块提供的接口：
=================
1. POST /api/chat/ask      - 发起一次性问题（无需登录，适合简单集成）
2. POST /api/chat/conversation - 创建新对话（需登录，支持多轮对话）
3. GET  /api/chat/conversations - 获取对话列表
4. POST /api/chat/{conv_id}/message - 在对话中发送消息（多轮）
5. GET  /api/chat/{conv_id}/messages - 获取某对话的消息记录

接口设计说明：
=============
- /ask：单次问答，无状态，适合嵌入其他系统
- /conversation + /message：有状态的多轮对话，保存历史记录

为什么需要多轮对话？
=================
用户可能追问："那发票呢？"
单次问答不知道"那"指什么，
多轮对话可以看到上下文："如何申请退款？" → "那发票呢？"
"""

from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# 导入数据库和模型
from models.database import get_db
from models.conversation import Conversation, Message
from models.user import User

# 导入认证中间件
from middleware.auth import get_current_user

# 导入 RAG 核心链路
from core.rag_chain import ask_question

# 创建路由器
router = APIRouter(prefix="/api/chat", tags=["智能客服"])


class AskRequest(BaseModel):
    """
    单次问答请求模型

    question: 用户的问题，必填，最少1字符，最多1000字符
    """
    question: str = Field(..., min_length=1, max_length=1000)


class AskResponse(BaseModel):
    """
    单次问答响应模型

    answer: AI 生成的回答
    sources: 参考来源列表（来自知识库的哪些文档）
    """
    answer: str
    sources: List[dict]


@router.post("/ask")
async def single_ask(
    body: AskRequest,
):
    """
    单次问答接口（无需登录）

    适用场景：
    =========
    - 嵌入到公司官网的悬浮客服窗口
    - 第三方系统集成（通过 API 调用）
    - 快速测试 RAG 系统效果

    流程：
    =====
    用户问题 → 向量化 → ChromaDB 检索 → DeepSeek 生成 → 返回答案

    请求示例：
    =========
    POST /api/chat/ask
    {
        "question": "如何申请退款？"
    }

    成功响应 (200)：
    {
        "answer": "根据我们的退款政策...",
        "sources": [
            {"content": "退款流程是...", "metadata": {"source": "..."}}
        ]
    }

    错误响应：
    400 - 问题为空或过长
    500 - RAG 链处理失败（LLM 服务异常等）
    """
    # 调用 RAG 核心函数获取答案
    result = await ask_question(body.question)

    return AskResponse(
        answer=result["answer"],
        sources=result["sources"],
    )


class ConversationCreate(BaseModel):
    """创建对话请求"""
    title: str = Field(default="新对话", max_length=200)


class ConversationResponse(BaseModel):
    """对话响应"""
    id: int
    title: str
    created_at: str
    updated_at: str


@router.post("/conversation", response_model=ConversationResponse)
async def create_conversation(
    body: ConversationCreate = ConversationCreate(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    创建新的对话会话

    每次开启新的咨询时调用此接口创建一个空的对话容器。
    后续的所有消息都关联到此 conversation_id。

    为什么先创建对话再发消息？
    ===========================
    1. 可以给对话命名（如"关于退款的咨询"）
    2. 方便管理多个并行对话
    3. 支持查看历史对话列表
    """
    conv = Conversation(
        user_id=current_user.id,
        title=body.title,
    )

    db.add(conv)
    await db.flush()
    await db.refresh(conv)

    return ConversationResponse(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
    )


@router.get("/conversations")
async def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    获取当前用户的对话列表（分页）

    用于前端展示"历史对话"列表
    只返回当前登录用户的对话，不会泄露他人数据
    """
    # 查询总数
    count_result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    total = len(count_result.scalars().all())

    # 分页查询
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    conversations = result.scalars().all()

    return {
        "items": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
                "message_count": len(c.messages) if hasattr(c, 'messages') else 0,
            }
            for c in conversations
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


class MessageRequest(BaseModel):
    """发送消息请求"""
    content: str = Field(..., min_length=1, max_length=2000)


class MessageResponse(BaseModel):
    """消息响应"""
    id: int
    role: str
    content: str
    sources: List[dict] | None = None
    created_at: str


@router.post("/{conv_id}/message", response_model=MessageResponse)
async def send_message(
    conv_id: int,
    body: MessageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    在对话中发送消息（多轮对话）

    完整流程：
    =========
    1. 验证对话存在且属于当前用户
    2. 保存用户消息到数据库
    3. 调用 RAG 链生成回答
    4. 保存 AI 回答到数据库
    5. 更新对话的最后更新时间

    多轮 vs 单轮的区别：
    ===================
    单次问答 (/ask)：每次独立，不保留历史
    多轮对话 (/message)：保存完整聊天记录，支持上下文理解

    未来可扩展：
    ==========
    - 将历史消息作为上下文传入 LLM（实现真正的多轮记忆）
    - 目前版本每条消息独立处理，后续可优化为带历史的 RAG
    """
    # 查询对话是否存在
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conv_id,
            Conversation.user_id == current_user.id,
        )
    )
    conv = result.scalar_one_or_none()

    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")

    # 保存用户消息
    user_msg = Message(
        conversation_id=conv_id,
        role="user",
        content=body.content,
    )
    db.add(user_msg)
    await db.flush()
    await db.refresh(user_msg)

    # 调用 RAG 生成回答
    try:
        rag_result = await ask_question(body.content)

        # 保存 AI 回答
        assistant_msg = Message(
            conversation_id=conv_id,
            role="assistant",
            content=rag_result["answer"],
            sources=str(rag_result["sources"]),  # JSON 字符串存储
        )
        db.add(assistant_msg)
        await db.flush()
        await db.refresh(assistant_msg)

        return MessageResponse(
            id=assistant_msg.id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            sources=rag_result["sources"],
            created_at=assistant_msg.created_at.isoformat(),
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"生成回答失败: {str(e)}",
        )


@router.get("/{conv_id}/messages")
async def get_messages(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    获取对话中的所有消息（按时间正序排列）

    用于前端加载历史聊天记录
    """
    # 验证对话归属
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conv_id,
            Conversation.user_id == current_user.id,
        )
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")

    # 查询所有消息（按时间升序）
    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv_id)
        .order_by(Message.created_at.asc())
    )
    messages = msg_result.scalars().all()

    return {
        "conversation_id": conv_id,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "sources": eval(m.sources) if m.sources and m.role == "assistant" else None,
                "feedback": m.feedback,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ]
    }