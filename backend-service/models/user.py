"""
用户模型 - users 表

数据库表结构：
============
CREATE TABLE users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20)  DEFAULT 'user',
    is_active       BOOLEAN      DEFAULT TRUE,
    created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     DEFAULT CURRENT_TIMESTAMP
);

字段说明：
========
id: 用户唯一标识（自增主键）
username: 登录用户名，唯一（不能重复）
password_hash: 密码的 bcrypt 哈希值（不是明文密码！）
role: 角色 - user（普通用户）或 admin（管理员）
is_active: 账号是否启用（禁用后无法登录）

为什么密码字段叫 password_hash 而不是 password？
==============================================
命名即文档：看到变量名就知道存的是哈希值，不是明文
这是安全最佳实践，避免开发者误用
"""

from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

# 导入基类和混入类
from models.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """
    用户模型类

    继承自：
    - Base：提供 ORM 映射能力
    - TimestampMixin：自动添加 created_at 和 updated_at 字段

    类属性说明：
    ==========
    __tablename__：指定对应的数据库表名
    Mapped[类型]：类型注解，告诉 IDE 和 ORM 这个字段的类型
    mapped_column()：定义列的详细约束（长度、唯一性、默认值等）
    """

    # 数据库表名
    __tablename__ = "users"

    # 主键 ID，自增，整数类型
    id: Mapped[int] = mapped_column(
        primary_key=True,      # 主键
        autoincrement=True,    # 自增（1,2,3...）
    )

    # 用户名
    username: Mapped[str] = mapped_column(
        String(50),            # 最大50个字符
        unique=True,           # 唯一约束（不能重复注册相同用户名）
        index=True,            # 创建索引（加速按用户名查询）
        comment="用户名",      # 数据库注释（方便 DBA 查看）
    )

    # 密码哈希值
    password_hash: Mapped[str] = mapped_column(
        String(255),           # bcrypt 哈希值最长约60字符，255足够
        comment="密码哈希",
    )

    # 用户角色
    role: Mapped[str] = mapped_column(
        String(20),
        default="user",        # 默认角色是普通用户
        comment="角色: user/admin",
    )

    # 账号状态
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,          # 默认启用
        comment="是否启用",
    )