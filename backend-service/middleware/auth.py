"""
认证中间件模块 - 请求鉴权

什么是中间件/依赖注入？
=====================
FastAPI 的 Depends() 机制：
- 在接口函数参数中声明依赖
- FastAPI 自动执行依赖函数，获取返回值
- 类似于"前置拦截器"，在执行业务逻辑前先做检查

使用示例：
=========
@router.get("/protected")
async def protected_route(user: User = Depends(get_current_user)):
    return {"message": f"你好，{user.username}"}

FastAPI 会自动：
1. 从请求头提取 Token（HTTPBearer）
2. 验证 Token 是否有效（decode_token）
3. 查询数据库获取用户信息（get_db）
4. 把 User 对象传入 user 参数

两个依赖函数：
=============
1. get_current_user - 获取当前登录用户（普通用户+管理员都能用）
2. get_admin_user   - 获取当前管理员用户（仅限管理员）

权限级别设计：
============
未登录用户 → 无法访问需要认证的接口
    ↓
已登录用户 → 可以访问 user 级别接口 + admin 接口（如果角色是admin）
    ↓
管理员     → 可以访问所有接口（包括管理功能）
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# 导入 Token 解码函数
from core.auth import decode_token
# 导入数据库 Session
from models.database import get_db
# 导入用户模型
from models.user import User

# HTTPBearer 安全方案
# 要求客户端在请求头中携带：Authorization: Bearer <token>
# 这是 OAuth2 标准的认证方式
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    获取当前登录用户的依赖函数

    这个函数会被 FastAPI 自动调用，用于保护需要认证的接口。

    参数:
        credentials: 由 HTTPBearer 自动从 Authorization 头提取的 Token
        db: 数据库 Session（由 get_db 提供）

    返回值:
        User 对象（包含 id、username、role 等完整信息）

    异常:
        401 - Token 无效、过期或格式错误
        401 - 用户不存在或已被禁用

    使用方式：
    ========
    @router.get("/my-profile")
    async def my_profile(current_user: User = Depends(get_current_user)):
        return current_user  # 直接拿到完整的用户对象
    """
    # credentials.credentials 就是 Token 字符串本身
    # （去掉了 "Bearer " 前缀）
    token_data = decode_token(credentials.credentials)

    # 如果解码失败（Token 无效或过期），返回 401 错误
    if token_data is None:
        raise HTTPException(status_code=401, detail="无效的 Token")

    # Token 有效，但还需要确认用户是否还存在且未被禁用
    # 因为：Token 有7天有效期，这期间用户可能被删除或禁用
    result = await db.execute(
        select(User).where(User.id == int(token_data["sub"]))
    )
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="用户不存在或已禁用")

    # 全部通过，返回用户对象
    return user


async def get_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    获取当前管理员的依赖函数

    这是一个"二次验证"的依赖：
    - 先通过 get_current_user 确认是有效用户
    - 再检查该用户的角色是否为 admin

    为什么不直接写在一个函数里？
    ============================
    为了复用和组合：
    - 有些接口只需要登录即可（get_current_user）
    - 有些接口需要管理员权限（get_admin_user）
    - get_admin_user 内部调用 get_current_user，避免重复代码

    使用示例：
    ========
    @router.post("/admin/delete-user")
    async def delete_user(admin: User = Depends(get_admin_user)):
        # 只有 role="admin" 的用户才能到达这里
        pass

    权限矩阵：
    =======
    接口                    | 普通用户 | 管理员 | 未登录
    ------------------------|---------|--------|------
    无需认证的接口           | ✅      | ✅     | ✅
    Depends(get_current_user)| ✅      | ✅     | ❌ (401)
    Depends(get_admin_user)  | ❌(403) | ✅     | ❌ (401)
    """
    # 检查用户角色是否为 admin
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")

    # 是管理员，放行
    return current_user