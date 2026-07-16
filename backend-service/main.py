"""
FastAPI 应用入口文件

这是整个后端服务的启动入口，
类似于一个项目的"大门"，所有请求都从这里进入。

主要职责：
=========
1. 创建 FastAPI 应用实例
2. 注册路由（接口地址）
3. 配置生命周期（启动/关闭时的操作）
4. 启动服务器

启动方式：
=========
开发模式：python main.py
生产模式：uvicorn main:app --host 0.0.0.0 --port 8000

访问地址：
=========
- API 文档（Swagger UI）：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health
- ReDoc 文档：http://localhost:8000/redoc
"""

import uvicorn
from fastapi import FastAPI
from config.settings import settings

# 导入认证路由模块
from api.auth import router as auth_router
# 导入知识库管理路由模块
from api.knowledge import router as knowledge_router
# 导入智能客服问答路由模块
from api.chat import router as chat_router

# 上下文管理器：用于定义应用的生命周期事件
from contextlib import asynccontextmanager

# ============================================================
# 重要！导入所有模型类
# 为什么需要显式导入？
# ===================
# SQLAlchemy 需要知道所有模型类才能创建对应的表
# 如果不导入，Base.metadata.create_all 找不到这些类，表就不会被创建
# 这些 import 看起来"没用"（没有使用导入的对象），
# 但实际上是触发 ORM 模型注册的必要操作
# ============================================================
import models.user          # 用户模型 → users 表
import models.knowledge     # 知识库文档模型 → knowledge_docs 表
import models.conversation  # 对话模型 → conversations + messages 表

# 导入数据库初始化函数
from models.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理函数

    lifespan 是 FastAPI 推荐的启动/关闭钩子方式
    替代了旧版的 on_event("startup") / on_event("shutdown")

    工作原理：
    =========
    这是一个异步生成器函数（async + yield）
    yield 之前的代码：应用启动时执行
    yield 之后的代码：应用关闭时执行
    yield 本身：应用运行期间

    当前实现：
    =========
    启动时：初始化数据库（创建所有表）
    关闭时：（暂无操作，可以添加清理逻辑）
    """
    # 应用启动时执行：初始化数据库
    print("🚀 正在初始化数据库...")
    await init_db()
    print("✅ 数据库初始化完成")

    # yield 将控制权交给 FastAPI，开始处理请求
    yield

    # 应用关闭时执行的代码（如果有）
    # 例如：
    # - 关闭数据库连接池
    # - 刷新日志
    # - 释放资源


# 创建 FastAPI 应用实例
app = FastAPI(
    # API 标题（显示在 Swagger 文档页面）
    title="智能客服 RAG 系统",

    # API 描述
    description="基于企业知识库的智能客服",

    # 版本号
    version="0.1.0",

    # 生命周期管理函数
    lifespan=lifespan,
)

# 注册路由
# include_router 把子路由添加到主应用
# 所有 /api/auth/* 的请求都会由 auth_router 处理
app.include_router(auth_router)
# 所有 /api/knowledge/* 的请求都会由 knowledge_router 处理
app.include_router(knowledge_router)
# 所有 /api/chat/* 的请求都会由 chat_router 处理（智能客服问答）
app.include_router(chat_router)


@app.get("/health")
async def health_check():
    """
    健康检查接口

    用于监控服务是否正常运行。

    使用场景：
    =========
    1. 负载均衡器定期检查：如果返回非200，将流量切换到其他节点
    2. Docker/K8s 健康探针：容器异常时自动重启
    3. 运维监控：Zabbix/Prometheus 定期调用

    返回值示例：
    ==========
    {
        "status": "ok",
        "message": "智能客服系统运行中"
    }
    """
    return {
        "status": "ok",
        "message": "智能客服系统运行中",
    }


if __name__ == "__main__":
    """
    直接运行此文件时启动开发服务器

    __name__ == "__main__" 判断：
    ===========================
    - python main.py → __name__ 是 "__main__" → 执行这里
    - uvicorn main:app → __name__ 是 "main" → 不执行这里

    reload=True：热重载（代码修改后自动重启服务器）
    仅用于开发环境，生产环境不要开启（会消耗性能且不稳定）
    """
    uvicorn.run(
        "main:app",            # 应用位置：main 模块的 app 对象
        host=settings.host,    # 监听地址（0.0.0.0 表示所有网卡）
        port=settings.port,    # 监听端口
        reload=True,           # 开发模式热重载
    )