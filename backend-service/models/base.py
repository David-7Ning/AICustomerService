"""
ORM 基类模块 - 所有数据模型的父类

什么是 Base？
============
SQLAlchemy 要求所有模型类继承自一个"基类"
这个基类提供了 ORM 的核心功能：
- 将 Python 类映射到数据库表
- 提供 CRUD 操作（增删改查）
- 支持关系定义（外键、关联查询等）

什么是 Mixin（混入类）？
=====================
Python 的多继承机制，用于给多个类添加共同的功能

TimestampMixin 的作用：
====================
自动为每个模型添加 created_at 和 updated_at 字段
避免在每个模型中重复写这两个字段
"""

from datetime import datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import DateTime, func


class Base(DeclarativeBase):
    """
    声明式基类 - 所有 ORM 模型必须继承此类

    继承后，SQLAlchemy 会自动识别该类为数据模型，
    并根据类属性生成对应的数据库表结构。

    使用示例：
    ========
    class User(Base):
        __tablename__ = "users"
        id: Mapped[int] = mapped_column(primary_key=True)
        # ... 其他字段
    """
    pass


class TimestampMixin:
    """
    时间戳混入类 - 自动记录创建和更新时间

    为什么需要时间戳？
    =================
    1. 数据追踪：知道这条记录是什么时候创建/修改的
    2. 排序：按时间排序显示列表
    3. 审计：排查问题时可以追溯历史
    4. 缓存控制：判断数据是否需要更新

    使用方式：
    =========
    class User(Base, TimestampMixin):  # 多继承，同时获得 Base 和 TimestampMixin 的功能
        __tablename__ = "users"
        # 不需要手动定义 created_at 和 updated_at，自动拥有！

    生成的 SQL 等价于：
    CREATE TABLE users (
        ...
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )
    """

    # 创建时间：第一次插入时自动设置为当前时间
    # server_default=func.now()：使用数据库的当前时间
    # 好处：即使应用服务器和数据库服务器时间不同步，也能保证准确
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        comment="创建时间",
    )

    # 更新时间：每次更新记录时自动刷新
    # onupdate=func.now()：UPDATE 操作时自动更新为当前时间
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间",
    )