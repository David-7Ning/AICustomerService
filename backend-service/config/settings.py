"""
全局配置模块 - 集中管理所有配置项

为什么需要配置文件？
==================
1. 安全：敏感信息（API Key、密码）不要写在代码里
2. 灵活：不同环境（开发/测试/生产）使用不同配置
3. 可维护：修改配置不需要改代码，只需改 .env 文件

配置加载优先级：
==============
1. 环境变量（最高优先级）
2. .env 文件（第二优先级）
3. 代码中的默认值（最低优先级）

使用方式：
========
# 在代码中使用
from config.settings import settings
api_key = settings.llm_api_key  # 自动从环境变量或 .env 文件读取

# .env 文件示例
LLM_API_KEY=sk-xxxxxxxxxxxxxx
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/db
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    配置类 - 继承自 Pydantic BaseSettings

    Pydantic Settings 的优势：
    ========================
    1. 自动类型转换（字符串 "8000" → int 8000）
    2. 配置验证（类型不对会报错，而不是运行时崩溃）
    3. IDE 支持（自动补全、类型提示）
    4. 从 .env 文件自动加载
    """

    # ============================================================
    # LLM（大语言模型）配置
    # ============================================================

    # DeepSeek API 密钥
    # 获取地址：https://platform.deepseek.com/
    # 注册后创建 API Key，充值后即可使用
    llm_api_key: str = ""

    # DeepSeek API 地址
    # 兼容 OpenAI 接口格式，所以用 langchain-openai 库调用
    llm_base_url: str = "https://api.deepseek.com"

    # 模型名称
    # deepseek-chat：通用对话模型，性价比高
    # deepseek-reasoner：推理模型，适合复杂问题（更贵）
    llm_model_name: str = "deepseek-chat"

    # ============================================================
    # Embedding（向量化模型）配置
    # ============================================================

    # Embedding 模型名称
    # BAAI/bge-large-zh-v1.5：目前中文效果最好的开源模型之一
    # 首次使用时会自动从 HuggingFace 下载（约 1.3GB）
    embedding_model_name: str = "BAAI/bge-large-zh-v1.5"

    # 运行设备
    # cpu：使用 CPU（开发阶段够用）
    # cuda：使用 NVIDIA GPU（生产环境推荐，速度快10-50倍）
    # mps：Apple Silicon GPU（Mac M1/M2/M3）
    embedding_device: str = "cpu"

    # ============================================================
    # 数据库配置
    # ============================================================

    # 数据库连接 URL
    # 格式：数据库驱动+异步驱动://用户名:密码@主机:端口/数据库名
    #
    # SQLite（开发环境，无需安装数据库服务器）：
    #   sqlite+aiosqlite:///./data/app.db
    #   特点：零配置、文件数据库、适合开发和测试
    #
    # PostgreSQL（生产环境推荐）：
    #   postgresql+asyncpg://postgres:password@localhost:5432/rag_db
    #   特点：高性能、支持并发、适合生产环境
    database_url: str = "sqlite+aiosqlite:///./data/app.db"

    # ============================================================
    # 向量数据库配置
    # ============================================================

    # ChromaDB 数据持久化目录
    # 所有向量数据存储在这个目录下
    # 重启服务后数据不会丢失
    # 不要把此目录加入 .gitignore（除非你确定不需要版本控制）
    chroma_persist_dir: str = "./data/chroma_db"

    # ============================================================
    # 服务配置
    # ============================================================

    # 监听地址
    # 0.0.0.0：监听所有网卡（可以被外部访问）
    # 127.0.0.1：只监听本机（只能在本机访问）
    host: str = "0.0.0.0"

    # 监听端口
    port: int = 8000

    # ============================================================
    # JWT（JSON Web Token）配置
    # ============================================================

    # HuggingFace 镜像地址
    # 国内访问慢或无法连接时使用镜像站
    hf_endpoint: str = "https://huggingface.co"

    # JWT 签名密钥
    # ⚠️ 生产环境必须更换为随机生成的强密钥！
    # 可以用命令生成：python -c "import secrets; print(secrets.token_urlsafe(32))"
    # 密钥泄露意味着任何人都可以伪造 Token
    secret_key: str = "dev-secret-key-change-in-production"

    class Config:
        """
        Pydantic Settings 内部配置类

        env_file: 指定 .env 文件路径
        - 程序启动时自动读取该文件
        - 文件中的每一行格式：KEY=VALUE
        - 以 # 开头的是注释
        - 空行会被忽略

        env_file_encoding: 文件编码
        - utf-8 支持中文配置值
        """
        env_file = ".env"
        env_file_encoding = "utf-8"


# 创建全局唯一的配置实例
# 整个应用通过这个对象访问所有配置
settings = Settings()