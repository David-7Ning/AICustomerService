"""
数据库连接配置模块

什么是 ORM（对象关系映射）？
==========================
直接写 SQL：SELECT * FROM users WHERE id = 1
用 ORM 写：User.query.get(1)

ORM 的好处：
===========
1. 不用记 SQL 语法，用 Python 代码操作数据库
2. 自动处理不同数据库的差异（MySQL/PostgreSQL/SQLite）
3. 防止 SQL 注入攻击（参数化查询）

我们用的 ORM 框架：SQLAlchemy
============================
- Python 最流行的 ORM 库
- 支持同步和异步（我们用异步版本）
- FastAPI 官方推荐

异步 vs 同步：
============
同步（sync）：一次只能处理一个请求，其他请求排队等待
异步（async）：可以同时处理多个请求（类似餐厅服务员同时服务多桌）

为什么用异步？
============
FastAPI 是异步框架，如果数据库操作是同步的，
会阻塞整个服务器（一个慢查询卡住所有用户）。
异步数据库驱动让 I/O 操作不阻塞事件循环。
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from config.settings import settings

# 创建异步数据库引擎
# engine = 数据库连接池的管理者
# 类比：引擎 = 车队调度中心，负责分配车辆（连接）
engine = create_async_engine(
    # 从 .env 文件读取数据库 URL
    # 示例：
    # SQLite: sqlite+aiosqlite:///./rag.db
    # PostgreSQL: postgresql+asyncpg://user:pass@localhost/rag_db
    settings.database_url,

    # echo=False：不打印 SQL 语句到控制台
    # 开发时可以设为 True 方便调试，生产环境设为 False 提升性能
    echo=False,
)

# 创建 Session 工厂
# Session = 与数据库的一次"会话"，用于执行 CRUD 操作
# async_sessionmaker = 异步版本的 Session 工厂
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    # expire_on_commit=False：提交后对象仍然可用
    # 默认为 True，提交后访问属性会触发重新查询
    # 设为 False 可以避免不必要的查询
    expire_on_commit=False,
)


async def get_db():
    """
    数据库 Session 依赖 - 供 FastAPI 接口使用

    这是一个"生成器函数"（yield 关键字），FastAPI 会特殊处理：

    工作流程：
    =========
    1. 接口被调用时，执行到 yield session → 返回 session 给接口使用
    2. 接口执行完毕后，继续执行 yield 后面的代码（commit 或 rollback）

    为什么这样设计？
    ================
    确保每个请求都有独立的 Session
    请求成功 → 自动提交事务
    请求异常 → 自动回滚事务（数据不会处于不一致状态）

    使用示例：
    ========
    @router.get("/users")
    async def get_users(db: AsyncSession = Depends(get_db)):
        result = await db.execute(select(User))
        return result.scalars().all()
        # 函数结束后，get_db() 会自动 commit 或 rollback
    """
    async with AsyncSessionLocal() as session:
        try:
            # 把 Session 交给接口函数使用
            yield session

            # 如果接口没有抛出异常，提交事务（保存所有更改）
            await session.commit()
        except Exception:
            # 如果接口抛出异常，回滚事务（撤销所有更改）
            # 这保证了数据的原子性：要么全部成功，要么全部失败
            await session.rollback()

            # 继续抛出异常，让上层（FastAPI）返回错误响应
            raise


async def init_db():
    """
    初始化数据库 - 创建所有表

    在服务启动时调用（main.py 的 lifespan 中）

    做了什么？
    =========
    根据 Base 的子类定义，自动创建对应的数据库表

    Base.metadata.create_all 会：
    1. 找到所有继承自 Base 的模型类（User、KnowledgeDoc 等）
    2. 检查表是否已存在
    3. 不存在则 CREATE TABLE

    注意事项：
    =========
    - 只会创建新表，不会修改已有表的结构
    - 生产环境建议使用 Alembic 进行数据库迁移
      （可以安全地修改表结构而不丢失数据）
    """
    from models.base import Base

    # engine.begin() 开启一个事务
    # run_sync() 在事务中运行同步的 create_all
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)