"""
认证接口模块 - 登录 & 注册 API

本模块提供两个接口：
==================
1. POST /api/auth/register - 用户注册
2. POST /api/auth/login    - 用户登录

FastAPI 接口基础概念：
===================
- @router.post()：定义 POST 请求的处理函数
- async def：异步函数，不阻塞服务器
- Depends()：依赖注入，自动获取数据库 Session 等
- BaseModel：请求/响应的数据模型（类似 TypeScript 的 interface）

调用示例（curl）：
===============
注册：
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"123456"}'

登录：
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"123456"}'
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# 导入数据库 Session 依赖
from models.database import get_db
# 导入用户模型
from models.user import User
# 导入认证工具函数
from core.auth import hash_password, verify_password, create_token
# Pydantic：数据验证库，用于定义请求/响应格式
from pydantic import BaseModel, Field

# 创建路由器
# prefix="/api/auth"：所有路由都以 /api/auth 开头
# tags=["认证"]：在 Swagger 文档中归类显示
router = APIRouter(prefix="/api/auth", tags=["认证"])


class RegisterRequest(BaseModel):
    """
    注册请求数据模型

    Field(...) 的作用：
    ================
    - ... 表示必填字段（不能为空）
    - min_length/max_length：长度限制
    - FastAPI 会自动验证这些规则，不满足则返回 400 错误
    """
    username: str = Field(..., min_length=3, max_length=50)   # 用户名：3-50字符
    password: str = Field(..., min_length=6, max_length=100) # 密码：6-100字符


class LoginRequest(BaseModel):
    """登录请求数据模型"""
    username: str  # 用户名
    password: str  # 密码


class TokenResponse(BaseModel):
    """
    登录/注册成功后的响应数据模型

    response_model=TokenResponse 告诉 FastAPI：
    返回值必须符合这个格式，否则报错
    """
    access_token: str      # JWT Token 字符串
    token_type: str = "bearer"  # Token 类型，固定为 "bearer"
    username: str          # 用户名（方便前端直接使用）
    role: str              # 角色（方便前端判断权限）


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    用户注册接口

    参数:
        body: 包含 username 和 password 的 JSON 数据
        db: 由 FastAPI 自动注入的数据库 Session

    流程:
        1. 检查用户名是否已存在
        2. 密码哈希后存入数据库
        3. 生成 JWT Token 并返回

    成功响应 (200):
        {
            "access_token": "eyJ...",
            "token_type": "bearer",
            "username": "test",
            "role": "user"
        }

    错误响应:
        400 - 用户名已存在
    """
    # 查询用户名是否已被注册
    result = await db.execute(
        select(User).where(User.username == body.username)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名已存在")

    # 创建新用户对象
    user = User(
        username=body.username,
        password_hash=hash_password(body.password),  # 密码哈希后存储
        role="user",  # 默认角色是普通用户
    )

    # 添加到数据库事务
    db.add(user)

    # flush()：发送 SQL 到数据库但不提交
    # 此时数据库已经分配了自增 ID
    await db.flush()

    # refresh()：从数据库重新加载最新数据（包括刚生成的 ID）
    await db.refresh(user)

    # 为新用户生成 JWT Token
    token = create_token(user.id, user.username, user.role)

    # 返回 Token 信息
    return TokenResponse(
        access_token=token,
        username=user.username,
        role=user.role,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录接口

    参数:
        body: 包含 username 和 password 的 JSON 数据
        db: 由 FastAPI 自动注入的数据库 Session

    流程:
        1. 根据用户名查找用户
        2. 验证密码是否正确
        3. 检查账号状态（是否被禁用）
        4. 生成 JWT Token 并返回

    安全设计：
    =========
    - 不明确提示"用户不存在"还是"密码错误"
    - 统一返回"用户名或密码错误"（防止枚举攻击）
    - 即使账号密码正确，禁用用户也无法登录

    成功响应 (200): 同注册接口
    错误响应:
        401 - 用户名或密码错误
        403 - 账号已被禁用
    """
    # 根据用户名查询用户
    result = await db.execute(
        select(User).where(User.username == body.username)
    )
    user = result.scalar_one_or_none()

    # 验证用户是否存在 + 密码是否正确
    # 注意：这里不区分"用户不存在"和"密码错误"，统一返回相同错误信息
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 检查账号是否被禁用
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    # 生成并返回 Token
    token = create_token(user.id, user.username, user.role)
    return TokenResponse(
        access_token=token,
        username=user.username,
        role=user.role,
    )