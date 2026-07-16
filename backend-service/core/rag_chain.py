"""
RAG 问答链路模块 - 核心业务逻辑

什么是 RAG（Retrieval-Augmented Generation）？
=============================================
检索增强生成 = 搜索 + 生成

传统 LLM 的问题：
- 只能基于训练数据回答，不知道你公司的最新政策
- 可能"幻觉"（编造不存在的信息）

RAG 的解决方案：
1. 用户提问
2. 先在你的知识库里搜索相关内容（检索）
3. 把搜索到的内容 + 问题一起发给 LLM
4. LLM 基于这些真实内容生成回答（增强生成）

类比：考试开卷
- 传统 LLM = 闭卷考试，全靠记忆（可能有错）
- RAG = 开卷考试，可以翻阅教材（答案准确）

完整流程图：
===========
用户问题 "如何申请退款？"
    ↓
[1] Embedding：把问题转成向量 [0.12, -0.34, ...]
    ↓
[2] 向量检索：在 ChromaDB 中找最相似的5段知识
    ↓ 返回结果示例：
    "退款流程：1. 登录后台 2. 进入订单管理 3. 点击申请退款..."
    "退款到账时间：3-5个工作日..."
    ...
    ↓
[3] 构建 Prompt：
    ┌──────────────────────────────────────┐
    │ 系统：你是客服助手，请基于以下知识回答 │
    │ 知识：{上面检索到的5段内容}            │
    │ 用户：如何申请退款？                    │
    └──────────────────────────────────────┘
    ↓
[4] 调用 DeepSeek LLM 生成回答
    ↓
返回："根据我们的退款政策，您可以按以下步骤操作：1.登录后台..."
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

from config.settings import settings
from core.vectordb import get_vectordb


def get_llm():
    """
    初始化大语言模型（LLM）

    我们使用 DeepSeek，因为它：
    - 兼容 OpenAI 接口格式（LangChain 原生支持）
    - 中文能力强
    - 价格便宜（是 GPT-4 的几十分之一）
    - 国内访问快

    参数说明：
        temperature: 温度参数，控制回答的创造性
        - 0.0 = 完全确定性，每次问同样的问题得到相同回答
        - 0.1 = 几乎确定性，允许微小变化（我们用的值）
        - 0.7 = 较有创造性，适合写诗、头脑风暴
        - 1.0 = 高度随机，可能答非所问

        为什么用低温度？
        因为客服场景需要稳定、准确的回答，
        不需要 AI "发挥创意"
    """
    return ChatOpenAI(
        # 模型名称，从 .env 读取，默认 deepseek-chat
        model=settings.llm_model_name,

        # API 地址，DeepSeek 的接口兼容 OpenAI 格式
        base_url=settings.llm_base_url,

        # API 密钥，需要在 DeepSeek 平台注册获取
        api_key=settings.llm_api_key,

        # 低温度让回答更稳定、忠实于知识库内容
        temperature=0.1,
    )


# 系统提示词（System Prompt）
# 这是控制 LLM 行为的"指令集"，非常重要！
# 写得好 → 回答准确、不编造
# 写得差 → 可能出现"幻觉"、答非所问
SYSTEM_PROMPT = """你是一个智能客服助手。请严格基于以下知识库内容回答用户问题。

规则：
1. 只使用提供的知识库内容回答，不要编造信息
2. 如果知识库中没有相关信息，请如实告知"抱歉，我暂时无法回答这个问题"
3. 回答要简洁、专业、有礼貌
4. 可以适当引用知识库中的原文

参考知识：
{context}"""


def create_rag_chain():
    """
    创建 RAG 问答链（使用 LangChain LCEL 语法）

    LCEL（LangChain Expression Language）是什么？
    ==========================================
    LangChain 提供的一种声明式语法，用 | 管道符把多个组件串起来
    数据从左到右自动流动，类似 Unix 管道：cat file | grep keyword | wc -l

    这条链的结构：
    ====================
    用户输入: "如何退款？"
        ↓
    {"context": retriever, "question": RunnablePassthrough()}
        ↑                        ↑
    从向量库检索相关内容      原样传递用户问题
        ↓                        ↓
    ChatPromptTemplate（组装成完整的 Prompt）
        ↓
    LLM（DeepSeek 生成回答）
        ↓
    StrOutputParser（提取纯文本字符串）
        ↓
    最终输出: "根据退款政策，您需要..."

    为什么这样设计？
    ================
    1. 可读性好：一眼就能看懂数据流向
    2. 可组合：每个组件都可以替换（换模型、换检索器等）
    3. 自动优化：LangChain 会自动批处理、缓存等
    """
    # 初始化 LLM
    llm = get_llm()

    # 初始化向量数据库
    vectordb = get_vectordb()

    # 把向量数据库转成"检索器"
    # 检索器的作用：接收一个问题，返回最相关的文档
    # search_kwargs={"k": 5} 表示每次返回最相似的 5 条
    # k 值越大，提供的信息越多，但可能引入噪声
    # k 值太小，可能遗漏关键信息
    # 一般建议 3-10，这里选 5 是经验值
    retriever = vectordb.as_retriever(search_kwargs={"k": 5})

    # 构建提示词模板
    # from_messages 创建多消息模板，模拟对话结构
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),   # 系统角色：定义 AI 的行为规则
        ("human", "{question}"),     # 用户角色：占位符，会被替换为实际问题
    ])

    # 用 LCEL 语法串联整条链
    chain = (
        # 第一步：准备输入数据
        {
            # context 字段：调用检索器，从向量库搜索相关知识
            # 这个过程是自动的：收到问题 → 向量化 → 相似度搜索 → 返回文本
            "context": retriever,

            # question 字段：RunnablePassthrough 表示"原样传递"
            # 用户输入什么就传什么，不做任何处理
            "question": RunnablePassthrough(),
        }
        | prompt       # 第二步：把数据和模板组装成完整的 Prompt
        | llm          # 第三步：发送给 LLM 生成回答
        | StrOutputParser()  # 第四步：提取纯文本（去掉多余的元数据）
    )

    return chain


async def ask_question(question: str) -> dict:
    """
    异步问答函数 - 对外暴露的主要接口

    参数:
        question: 用户的问题，例如 "如何申请退款？"

    返回值:
        {
            "answer": "根据退款政策...",   # AI 生成的回答
            "sources": [                   # 参考来源列表
                {
                    "content": "退款流程：...",  # 来源文本摘要
                    "metadata": {...}           # 元数据（文件名、页码等）
                },
                ...
            ]
        }

    为什么用异步（async/await）？
    =========================
    FastAPI 是异步框架，用异步不会阻塞服务器
    如果同时有100个用户提问，同步的话第100个要等前99个完成
    异步的话可以同时处理，响应更快

    使用示例：
    --------
    result = await ask_question("怎么退货")
    print(result["answer"])      # 打印回答
    print(result["sources"])     # 打印参考来源
    """
    # 创建 RAG 链
    chain = create_rag_chain()

    # 异步调用链，传入用户问题
    # ainvoke = async invoke（异步调用）
    answer = await chain.ainvoke(question)

    # 再次获取检索器，用于提取参考来源
    vectordb = get_vectordb()
    retriever = vectordb.as_retriever(search_kwargs={"k": 5})

    # 获取本次检索用到的文档（用于展示给用户"答案来自哪里"）
    # 使用 ainvoke 方法（LangChain 1.x 标准接口）
    docs = await retriever.ainvoke(question)

    # 整理来源信息，每条只取前200字符（避免太长）
    sources = [
        {
            # 文档内容截断，避免前端展示过长
            "content": doc.page_content[:200],

            # 元数据包含：原始文件名、页码、段落位置等
            # 这些信息在存入向量库时由 document_loader 提供
            "metadata": doc.metadata,
        }
        for doc in docs
    ]

    # 返回回答 + 来源
    return {
        "answer": answer,
        "sources": sources,
    }