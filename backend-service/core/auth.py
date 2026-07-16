"""
用户认证模块 - JWT + 密码加密

认证流程：
=========
1. 用户注册：提交用户名+密码 → 存入数据库（密码哈希后存储）
2. 用户登录：提交用户名+密码 → 验证通过 → 返回 JWT Token
3. 后续请求：携带 Token → 服务端验证 Token → 获取用户身份

为什么需要认证？
===============
- 知识库管理（上传/删除文档）只能管理员操作
- 对话记录需要关联到具体用户
- 不同角色有不同权限（普通用户 vs 管理员）

我们用的技术：
============
1. bcrypt - 密码哈希算法
   - 单向加密：明文 → 哈希值，无法逆向解密
   - 即使数据库泄露，攻击者也无法还原密码
   - 自带"盐"（salt），相同密码每次哈希结果不同

2. JWT (JSON Web Token) - 无状态令牌
   - 登录成功后生成一个加密字符串（Token）
   - Token 里包含：用户ID、用户名、角色、过期时间
   - 后续请求只需携带 Token，服务端无需查数据库即可验证
   - 优点：无状态、可扩展、适合分布式系统

Token 结构示例：
==============
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidXNlcm5hbWUiOiJhZG1pbiIsInJvbGUiOiJhZG1pbiIsImV4cCI6MTc4NDcyNDYyOH0.xxx
↑_________________________________↑ ↑_______________________________________________________↑ ↑___↑
         Header（算法信息）                    Payload（用户数据，Base64编码）              Signature（签名）
"""

from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
import bcrypt

from config.settings import settings


def hash_password(password: str) -> str:
    """
    密码哈希 - 把明文密码转成不可逆的哈希值

    参数:
        password: 用户输入的原始密码，如 "admin123"

    返回值:
        哈希后的字符串，如 "$2b$12$N9qo8uLOickgx2ZMRZoMy..."

    为什么不直接存明文？
    ================
    如果数据库被黑客攻破：
    - 存明文 → 所有用户的密码直接泄露
    - 存哈希 → 攻击者拿到的是一堆乱码，无法还原

    bcrypt 的安全机制：
    ================
    1. 加盐（salt）：自动添加随机数据，相同密码每次哈希结果不同
       例："123456" 第一次哈希 → $2b$12$abc...
           "123456" 第二次哈希 → $2b$12$xyz...  （完全不同！）

    2. 慢哈希：故意设计得很慢（约0.3秒）
       正常用户登录不受影响（0.3秒可以接受）
       但暴力破解变得极慢（试100万个密码需要3.4天）
    """
    # encode("utf-8")：把字符串转成 bytes（bcrypt 要求）
    # gensalt()：生成随机盐值
    # decode("utf-8")：把结果转回字符串（方便存入数据库）
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """
    验证密码 - 检查用户输入的密码是否正确

    参数:
        plain: 用户输入的明文密码
        hashed: 数据库中存储的哈希值

    返回值:
        True = 密码正确
        False = 密码错误

    工作原理：
    ========
    1. 取出哈希值中包含的盐（salt）
    2. 用同样的盐对输入的密码进行哈希
    3. 比较两次哈希结果是否一致
    """
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_token(user_id: int, username: str, role: str) -> str:
    """
    创建 JWT Token - 登录成功后调用

    参数:
        user_id: 数据库中的用户 ID
        username: 用户名
        role: 角色（user 或 admin）

    返回值:
        JWT 字符串，例如 "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.xxx"

    Token 中包含的信息（Payload）：
    ==============================
    {
        "sub": "1",            # subject，用户ID（必须转成字符串）
        "username": "admin",   # 用户名
        "role": "admin",       # 角色
        "exp": 1784724628      # 过期时间（Unix 时间戳）
    }

    过期时间设置：
    ===========
    当前设置为 7 天（timedelta(days=7)）
    - 太短：用户频繁要重新登录，体验差
    - 太长：Token 被盗后有风险
    - 7天是常见的折中选择
    """
    # 计算过期时间：当前 UTC 时间 + 7天
    expire = datetime.now(timezone.utc) + timedelta(days=7)

    # 构建 Token 载荷（Payload）
    payload = {
        "sub": str(user_id),          # 用户ID（JWT 规范要求 sub 是字符串）
        "username": username,          # 用户名
        "role": role,                  # 角色
        "exp": expire,                 # 过期时间
    }

    # 生成并返回 Token
    # algorithm="HS256"：使用 HMAC-SHA256 算法签名
    # settings.secret_key：签名密钥（只有服务器知道）
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    """
    解码并验证 JWT Token - 每次请求时调用

    参数:
        token: 客户端请求中携带的 Token 字符串

    返回值:
        成功 → dict（包含用户信息）：{"sub":"1", "username":"admin", ...}
        失败 → None（Token 无效或已过期）

    验证内容：
    =========
    1. 签名是否正确（确认 Token 是本服务器签发的）
    2. 是否已过期
    3. 格式是否合法

    安全提示：
    =========
    SECRET_KEY 绝对不能泄露！
    否则任何人都可以伪造任意用户的 Token
    """
    try:
        # 尝试验证并解码 Token
        return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except JWTError:
        # Token 无效、过期、格式错误等，返回 None
        return None