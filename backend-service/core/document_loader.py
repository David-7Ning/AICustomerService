"""
文档加载与解析模块 - 支持多种文件格式

这个模块负责：
1. 读取不同格式的文件（PDF、TXT、MD、DOCX）
2. 提取纯文本内容
3. 将长文本分割成小块（Chunking）

为什么需要分块（Chunking）？
==========================
问题：LLM 的上下文窗口有限（通常几千到几万字）
     如果把整个文档塞进去，会超出限制或丢失重要信息

解决方案：把长文档切成多个小段落，每个段落独立检索

类比：一本厚书
- 不分块 = 把整本书给 AI 看（看不完）
- 分块   = 按章节/段落拆开，需要哪部分就找哪部分

分块策略：
=========
我们使用"递归字符分割"（RecursiveCharacterTextSplitter）：
1. 先尝试按段落分隔符（\n\n）切分
2. 段落太长则按句子（\n）切分
3. 句子太长则按空格切分
4. 最后强制按字符数切断

参数说明：
=========
chunk_size=500：每个分块最大500个字符
chunk_overlap=50：相邻分块重叠50个字符
    为什么重叠？避免关键信息被截断在两个分块的边界上
    
    例：无重叠
    分块1: "...退款流程是先登录后台然后"
    分块2: "进入订单管理点击申请..." ← "然后"后面丢了！
    
    有重叠：
    分块1: "...退款流程是先登录后台然后进入订单"
    分块2: "...后台然后进入订单管理点击申请..." ← 完整保留！

支持的文件格式：
==============
.pdf  → PyPDF2 解析
.txt  → 直接读取
.md   → 直接读取（Markdown 格式）
.docx → python-docx 解析（可选）
"""

import os
from typing import List
# LangChain 1.x 文本分割器（从独立包导入）
from langchain_text_splitters import RecursiveCharacterTextSplitter
# LangChain 1.x Document 对象
from langchain_core.documents import Document

# 尝试导入 PDF 解析库
try:
    import PyPDF2
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

# 尝试导入 DOCX 解析库
try:
    from docx import Document as DocxDocument
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


def extract_text_from_pdf(file_path: str) -> str:
    """
    从 PDF 文件中提取文本

    参数:
        file_path: PDF 文件的完整路径

    返回值:
        提取出的所有文本内容（拼接所有页面）

    注意事项：
    =========
    - 扫描版 PDF（图片格式）无法提取文字，需要 OCR
    - 加密 PDF 可能无法读取
    - 复杂排版（表格、多栏）可能顺序混乱
    """
    if not HAS_PYPDF2:
        raise ImportError("请安装 PyPDF2: pip install PyPDF2")

    text_content = []

    # 以二进制模式打开 PDF 文件
    with open(file_path, "rb") as file:
        # 创建 PDF 阅读器对象
        reader = PyPDF2.PdfReader(file)

        # 遍历每一页
        for page_num, page in enumerate(reader.pages):
            # 提取当前页面的文本
            page_text = page.extract_text()

            if page_text and page_text.strip():
                text_content.append(page_text)

    # 用换行符连接所有页面的文本
    return "\n\n".join(text_content)


def extract_text_from_txt(file_path: str) -> str:
    """
    从 TXT 文件中提取文本

    参数:
        file_path: TXT 文件的完整路径

    返回值:
        文件的全部文本内容

    编码处理：
    =========
    优先使用 UTF-8，失败后尝试 GBK（中文 Windows 常用编码）
    再失败则使用 latin-1（兼容所有字节）
    """
    encodings = ["utf-8", "gbk", "latin-1"]

    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding) as file:
                return file.read()
        except UnicodeDecodeError:
            continue

    raise ValueError(f"无法解码文件: {file_path}")


def extract_text_from_docx(file_path: str) -> str:
    """
    从 DOCX 文件中提取文本

    参数:
        file_path: DOCX 文件的完整路径

    返回值:
        文档的全部文本内容（保留段落结构）

    DOCX 本质是 ZIP 包，包含 XML 文件
    python-docx 库帮我们解析这些 XML 提取文字
    """
    if not HAS_DOCX:
        raise ImportError("请安装 python-docx: pip install python-docx")

    doc = DocxDocument(file_path)

    # 提取所有段落的文本
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]

    return "\n\n".join(paragraphs)


def load_document(file_path: str, file_type: str) -> str:
    """
    根据文件类型选择对应的解析器

    参数:
        file_path: 文件的完整路径
        file_type: 文件扩展名（pdf/txt/md/docx）

    返回值:
        提取出的纯文本内容

    工厂模式：根据不同的输入调用不同的解析函数
    """
    file_type = file_type.lower().strip(".")

    # 调度到对应的解析函数
    loaders = {
        "pdf": extract_text_from_pdf,
        "txt": extract_text_from_txt,
        "md": extract_text_from_txt,  # Markdown 和 TXT 一样处理
        "markdown": extract_text_from_txt,
        "docx": extract_text_from_docx,
    }

    loader_func = loaders.get(file_type)
    if not loader_func:
        raise ValueError(f"不支持的文件格式: .{file_type}")

    return loader_func(file_path)


def split_text_into_chunks(
    text: str,
    source_name: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[Document]:
    """
    将长文本分割成小块

    参数:
        text: 要分割的长文本
        source_name: 来源文件名（存入元数据）
        chunk_size: 每个分块的最大字符数（默认500）
        chunk_overlap: 相邻分块的重叠字符数（默认50）

    返回值:
        Document 对象列表，每个包含：
        - page_content: 分块的文本内容
        - metadata: 元数据（来源文件名、分块索引等）

    为什么 chunk_size 选 500？
    ========================
    - 太小（100）：丢失上下文，语义不完整
    - 太大（2000）：检索精度下降，噪声增多
    - 500 是经验值，适合大多数中文知识库场景

    LangChain Document 对象结构：
    ============================
    Document(
        page_content="这是实际的文本内容...",
        metadata={
            "source": "manual.pdf",
            "chunk_index": 0,
        }
    )
    """

    # 创建文本分割器
    # separators：分割优先级从高到低
    # 1. "\n\n"：先按段落切（最理想，保持语义完整）
    # 2. "\n"：段落太长按行切
    # 3. " "：行太长按空格切（中文效果一般）
    # 4. ""：最后强制按字符切
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,       # 每块最大长度
        chunk_overlap=chunk_overlap, # 重叠长度
        length_function=len,         # 计算长度的函数（中文字符算1）
        separators=["\n\n", "\n", " ", ""],
    )

    # 执行分割
    chunks = text_splitter.split_text(text)

    # 将每块文本包装成 Document 对象，并添加元数据
    documents = []
    for index, chunk_text in enumerate(chunks):
        if chunk_text.strip():  # 忽略空白块
            doc = Document(
                page_content=chunk_text.strip(),
                metadata={
                    "source": source_name,      # 原始文件名
                    "chunk_index": index,        # 第几个分块
                    "total_chunks": len(chunks), # 总共几个分块
                },
            )
            documents.append(doc)

    return documents


def process_uploaded_file(file_path: str, filename: str, file_type: str) -> List[Document]:
    """
    完整的文件处理流程：解析 + 分块

    这是对外暴露的主函数，串联了解析和分块两个步骤。

    参数:
        file_path: 文件在服务器上的存储路径
        filename: 原始文件名（用户上传时的名称）
        file_type: 文件类型

    返回值:
        分块后的 Document 列表，可直接存入向量数据库

    使用示例：
    ========
    docs = process_uploaded_file("./uploads/manual.pdf", "产品手册.pdf", "pdf")
    vectordb.add_documents(docs)  # 存入向量库
    """
    print(f"📂 开始处理文件: {filename} ({file_type})")

    # 步骤1：根据文件类型提取文本
    raw_text = load_document(file_path, file_type)
    print(f"✅ 文本提取完成，共 {len(raw_text)} 个字符")

    if not raw_text.strip():
        raise ValueError("文件内容为空或无法提取文本")

    # 步骤2：将长文本分割成小块
    documents = split_text_into_chunks(raw_text, source_name=filename)
    print(f"✅ 文本分块完成，共 {len(documents)} 个分块")

    return documents