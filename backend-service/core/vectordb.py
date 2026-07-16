"""
向量数据库模块 - ChromaDB

什么是向量数据库？
=================
传统数据库存的是：姓名、年龄、价格... 这些结构化数据
向量数据库存的是：[0.12, 0.34, ...] 这种数字向量

为什么需要专门的向量数据库？
===========================
- 传统数据库（MySQL/SQLite）不能高效计算"向量相似度"
- 向量数据库专门为这个优化，可以在百万级数据中毫秒级找到最相似的几条

我们用的数据库：ChromaDB
========================
- 轻量级，适合中小规模知识库（百万级以下）
- 支持持久化：数据存在磁盘上，重启不丢失
- 内置相似度搜索算法（HNSW），速度极快
- 完全免费开源

数据存储结构：
============
Collection: knowledge_base（一个集合存放所有知识）
    └── Document 1: 向量 + 原始文本 + 元数据(文件名、页码等)
    └── Document 2: 向量 + 原始文本 + 元数据
    └── Document 3: ...
    └── ... (可以存数万到数十万条)

核心操作：
=========
1. add_documents()  → 存入知识（文档解析后调用）
2. similarity_search() → 搜索相似内容（用户提问时调用）
"""

import chromadb
from langchain_chroma import Chroma

# 导入 Embedding 模型，ChromaDB 需要知道怎么把文字转成向量
from core.embeddings import get_embeddings
from config.settings import settings

# 全局单例：数据库连接只创建一次
# 为什么用单例？
# 每次创建连接都要加载索引文件，很耗时
# 全局复用一个连接实例，性能更好
_chroma_instance = None


def get_vectordb() -> Chroma:
    """
    获取 ChromaDB 向量数据库实例（单例模式）

    返回值：
        Chroma 对象，可以进行文档存储和相似度检索

    使用示例：
        db = get_vectordb()
        # 搜索相似内容
        results = db.similarity_search("如何退款", k=5)  # 返回最相关的5条
    """
    global _chroma_instance

    # 第一次调用时初始化数据库连接
    if _chroma_instance is None:
        # PersistentClient：持久化客户端
        # 数据会保存到磁盘的 settings.chroma_persist_dir 目录下
        # 重启服务后数据不会丢失
        # 对比：EphemeralClient 是内存模式，重启就没了
        client = chromadb.PersistentClient(path=settings.chroma_persist_dir)

        # 创建/获取 LangChain 封装的 Chroma 集合
        _chroma_instance = Chroma(
            # ChromaDB 原生客户端
            client=client,

            # 集合名称：类似 MySQL 的"表名"
            # 所有知识库文档都存在这个集合里
            # 通过 metadata 字段区分不同来源（哪个文件、哪页等）
            collection_name="knowledge_base",

            # Embedding 函数：告诉 ChromaDB 怎么把文本转成向量
            # 当你添加文档或搜索时，ChromaDB 会自动调用这个函数
            embedding_function=get_embeddings(),
        )

    return _chroma_instance