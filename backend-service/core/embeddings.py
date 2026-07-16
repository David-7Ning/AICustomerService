"""
Embedding 模块 - 文本向量化

什么是 Embedding（嵌入/向量化）？
================================
把一段文字转换成一串数字（向量），例如：
- "苹果" → [0.12, -0.34, 0.56, ..., 0.78]  （共1024个数字）
- "水果" → [0.11, -0.32, 0.58, ..., 0.77]

文字意思越相近，它们的向量在数学空间中距离越近。
计算机不能直接理解文字，但可以快速计算两个向量的相似度。

为什么需要 Embedding？
====================
用户提问 → 需要在知识库中找相关内容
但无法直接比较"这段话和那段话像不像"
解决方案：都转成向量，用数学公式算距离，距离近 = 意思相关

我们用的模型：BAAI/bge-large-zh-v1.5
=====================================
- 目前中文效果最好的开源 Embedding 模型
- 输出维度：1024
- 完全免费，本地运行，数据不出本机
"""

from langchain_huggingface import HuggingFaceEmbeddings
from config.settings import settings

# 全局单例：模型只加载一次，后续调用直接复用
# 为什么用全局变量而不是模块顶层直接实例化？
# 因为模型文件很大（约1.3GB），加载需要几秒到几十秒
# 如果在 import 时就加载，会拖慢整个服务启动速度
# 延迟到第一次调用时才加载（懒加载）
_embeddings_instance = None


def get_embeddings() -> HuggingFaceEmbeddings:
    """
    获取 Embedding 模型实例（单例模式）

    返回值：
        HuggingFaceEmbeddings 对象，可以把文本转成向量

    使用示例：
        embeddings = get_embeddings()
        vector = embeddings.embed_query("你好世界")  # 返回一个1024维的向量
    """
    global _embeddings_instance

    # 第一次调用时初始化模型
    if _embeddings_instance is None:
        _embeddings_instance = HuggingFaceEmbeddings(
            # 模型名称，从 .env 配置文件读取，默认是 BAAI/bge-large-zh-v1.5
            model_name=settings.embedding_model_name,

            # 模型运行设备：cpu 或 cuda（GPU）
            # 开发阶段用 cpu 即可，生产环境有 GPU 可以改成 cuda 加速
            model_kwargs={"device": settings.embedding_device},

            # 归一化参数：把向量长度归一化为1
            # 为什么需要归一化？
            # 因为后面计算相似度时用的是"余弦相似度"
            # 归一化后，余弦相似度 = 点积运算，计算更快更稳定
            encode_kwargs={"normalize_embeddings": True},
        )

    return _embeddings_instance