# AI 智能客服系统

一个基于知识库问答的智能客服系统，支持文档上传、向量检索和 AI 驱动的问答功能。

## 项目架构

```
CustomerServiceRAG/
├── backend-service/          # FastAPI 后端服务
├── web-admin-frontend/       # 管理后台 (Vue 3)
├── web-user-frontend/        # 用户端 (Vue 3)
└── docs/                     # 文档
```

## 技术栈

### 后端
- **FastAPI** - Web 框架
- **LangChain** - RAG 核心框架
- **ChromaDB** - 向量数据库
- **Sentence-Transformers** - 本地 Embedding 模型 (BAAI/bge-large-zh-v1.5)
- **DeepSeek** - LLM 模型 (兼容 OpenAI API)
- **SQLite** - 关系型数据库
- **JWT** - 用户认证

### 前端
- **Vue 3** - 前端框架
- **Vite** - 构建工具
- **Vue Router** - 路由管理

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+

### 后端部署

1. 进入后端目录并创建虚拟环境：
```bash
cd backend-service
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

2. 安装依赖：
```bash
pip install -r requirements.txt
```

3. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 DeepSeek API Key
```

4. 启动服务：
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

后端服务将运行在 `http://localhost:8000`

### 前端部署

#### 管理后台
```bash
cd web-admin-frontend
npm install
npm run dev
```
访问 `http://localhost:5173`

#### 用户端
```bash
cd web-user-frontend
npm install
npm run dev
```
访问 `http://localhost:5174`

## 功能特性

-  **文档上传** - 支持 PDF、TXT 等格式的知识文档上传
-  **向量检索** - 基于 ChromaDB 的高效向量相似度搜索
- 🤖 **AI 问答** - 集成 DeepSeek 大模型，提供智能客服回答
- 👥 **用户管理** - 完整的用户认证和权限管理
- 📊 **管理后台** - 知识库管理和对话记录查看

## 项目结构

### 后端服务
```
backend-service/
├── api/              # API 路由
│   ├── auth.py       # 认证接口
│   ├── chat.py       # 对话接口
│   └── knowledge.py  # 知识库接口
├── core/             # 核心业务逻辑
│   ├── auth.py       # 认证逻辑
│   ├── document_loader.py  # 文档加载器
│   ├── embeddings.py # Embedding 模型
│   ├── rag_chain.py  # RAG 链
│   ── vectordb.py   # 向量数据库
├── models/           # 数据模型
├── middleware/       # 中间件
└── config/           # 配置管理
```

## 配置说明

复制 `.env.example` 为 `.env` 并配置以下参数：

```env
# LLM 配置
LLM_API_KEY=your_deepseek_api_key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL_NAME=deepseek-chat

# Embedding 模型配置
EMBEDDING_MODEL_NAME=BAAI/bge-large-zh-v1.5
EMBEDDING_DEVICE=cpu

# 数据库配置
DATABASE_URL=sqlite+aiosqlite:///./data/app.db
CHROMA_PERSIST_DIR=./data/chroma_db

# 服务配置
HOST=0.0.0.0
PORT=8000

# JWT 密钥
SECRET_KEY=your-secret-key
```

## API 文档

启动后端服务后，访问：
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

详细 API 文档请参考 [docs/API对接文档.md](docs/API对接文档.md)

## 许可证

MIT License