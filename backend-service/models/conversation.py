"""
对话模型 - conversations 和 messages 表

为什么需要两个表？
================
一个对话（Conversation）包含多条消息（Message）
这是"一对多"关系：
- 一个用户可以创建多个对话
- 每个对话包含多条问答消息

表结构设计：
==========
conversations（对话表）- 记录对话的元信息
messages（消息表）- 记录具体的每条消息

类似微信：
- 对话 = 聊天窗口（和某人的聊天）
- 消息 = 每条具体的文字/图片

conversations 表：
================
CREATE TABLE conversations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id),
    title       VARCHAR(200) DEFAULT '新对话',
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     DEFAULT CURRENT_TIMESTAMP
);

messages 表：
===========
CREATE TABLE messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER REFERENCES conversations(id),
    role             VARCHAR(20),      -- 'user' 或 'assistant'
    content          TEXT,             -- 消息内容
    sources          TEXT,             -- 参考来源（JSON格式，可为空）
    feedback         VARCHAR(20),      -- 用户反馈：满意/不满意
    created_at       DATETIME          DEFAULT CURRENT_TIMESTAMP
);
"""

from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


class Conversation(Base):
    """
    对话模型 - 表示一次完整的客服会话

    用户每次开始新咨询时创建一个新的 Conversation，
    后续的所有问答消息都归属到这个 Conversation 下。
    """

    __tablename__ = "conversations"

    # 主键 ID
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # 所属用户 ID（外键）
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        index=True,             # 创建索引，加速按用户查询
        comment="用户ID",
    )

    # 对话标题
    # 可以根据第一条问题自动生成，或由用户手动修改
    title: Mapped[str] = mapped_column(
        String(200),
        default="新对话",       # 默认标题
        comment="对话标题",
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
    )

    # 更新时间（最后一条消息的时间）
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # 关系定义：一个对话包含多条消息
    # relationship() 让 ORM 能够通过 conversation.messages 访问所有关联的消息
    # lazy="selectin"：访问时自动加载所有关联消息（避免 N+1 查询问题）
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",   # 反向引用：message.conversation
    )


class Message(Base):
    """
    消息模型 - 对话中的单条消息

    包含用户的问题和 AI 的回答，
    以及回答的参考来源和用户反馈。
    """

    __tablename__ = "messages"

    # 主键 ID
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # 所属对话 ID（外键）
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id"),
        index=True,             # 加速按对话查询消息
    )

    # 消息角色
    role: Mapped[str] = mapped_column(
        String(20),
        comment="user / assistant",  # 用户提问 或 AI 回答
    )

    # 消息内容
    content: Mapped[str] = mapped_column(
        Text,                   # 使用 TEXT 类型支持长文本
        comment="消息内容",
    )

    # 参考来源（仅 assistant 角色有值）
    # 存储 JSON 字符串，记录 AI 回答参考了哪些知识库文档
    # 例如：[{"content": "...", "metadata": {"source": "manual.pdf", "page": 5}}]
    sources: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,          # 允许为空（user 角色的消息没有来源）
        comment="参考来源(JSON)",
    )

    # 用户反馈（可选）
    # 用于收集数据，改进 RAG 系统质量
    feedback: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,          # 允许为空（用户可能不评价）
        comment="satisfied/unsatisfied",
    )

    # 消息创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
    )

    # 反向关系：消息所属的对话
    conversation: Mapped["Conversation"] = relationship(
        back_populates="messages",
    )