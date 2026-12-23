# Jarvis —— 工业智能知识问答平台

面向工业场景的本地知识库智能问答平台：上传中文工业 PDF，本地 BGE-M3 向量化存入 ChromaDB，
由 LangChain Function Calling Agent 自主选择工具完成检索、计算与回答，并附来源页码引用。

## 快速开始（推荐）

**双击 `Jarvis.exe` 即可。** 启动器会自动拉起服务并打开浏览器（http://127.0.0.1:8000），
关闭启动器窗口即停止服务。前后端由同一端口托管，无需再单独启动前端。

> `Jarvis.exe` 是一个轻量启动器：调用项目内的 `.venv` Python 启动 uvicorn。
> 如需重新构建 exe：`build-venv\Scripts\python.exe -m PyInstaller launcher.spec`

## 功能特性

- **模型 API 管理中心**：OpenAI / DeepSeek / 通义千问 / 智谱 / Ollama / OpenAI 兼容接口，支持增删改、默认模型、连接测试；API Key 本地 Fernet 加密存储，永不明文返回
- **知识库管理**：多知识库隔离、PDF 多文件拖拽上传、解析/向量化状态、删除同步清理向量、单文档重建索引、扫描版 PDF 检测（提示需 OCR，不静默生成空库）
- **RAG 引擎**：PyMuPDF 解析 → 中文优化 RecursiveCharacterTextSplitter（默认 800/120，可配置）→ 本地 BGE-M3 Embedding（CPU/CUDA 自动检测、本地缓存、单例常驻）→ ChromaDB 本地持久化；支持相似度与 MMR 检索、Metadata Filter、Top-K 与相似度阈值
- **Agent（Function Calling）**：`knowledge_base_search` / `document_search` / `document_summary` / `knowledge_base_stats` / `calculate_tool`（AST 白名单安全计算，非 eval）；多轮工具调用、迭代上限与超时保护、调用过程 SSE 可视化
- **回答引用**：来源文件名 + 页码 + 相关度，可展开原文片段；知识库无依据时明确告知，不编造
- **前端**：React + TypeScript + Vite + Tailwind，Apple 风格设计，浅色/深色模式，SSE 流式输出与工具执行时间线动画

## 目录结构

```
industrial-rag-agent/
├── backend/
│   ├── main.py                  # FastAPI 入口
│   ├── api/                     # models / knowledge_base / documents / rag / agent / conversations
│   ├── core/                    # config.py / security.py（加密）
│   ├── services/                # llm_factory / embedding / pdf_parser / document_processor
│   │                            # vector_store / rag_service / agent_service
│   ├── tools/                   # 5 个 Agent 工具
│   ├── schemas/  database/  utils/
├── frontend/                    # React + TS + Vite + Tailwind
├── data/                        # uploads / chroma / models / database（本地数据）
├── tests/                       # 单元测试
├── start.sh / start.bat
└── requirements.txt
```

## 环境要求

- Python 3.11+（本机已用 3.14 验证）
- Node.js 18+（仅前端需要；后端可独立运行，API 文档在 /docs）

## 安装与启动

```bash
# 1. 后端
cd industrial-rag-agent
python -m venv .venv
# Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip install -r requirements.txt    # 或 Linux: .venv/bin/pip

# 2. 配置（可选）：复制 .env.example 为 .env
#    - 可在 .env 中预配置大模型（LLM_API_KEY 等），启动时自动导入「模型管理」，之后仍可在界面修改
#    - 推荐留空 LLM_API_KEY，通过前端「模型管理」配置（加密存储）
cp .env.example .env

# 3. 启动后端
.venv/Scripts/python.exe -m backend.main        # http://127.0.0.1:8000

# 4. 前端（可选，需 Node.js）
cd frontend && npm install && npm run dev       # http://127.0.0.1:5173
```

也可直接运行 `./start.sh`（Git Bash）或 `start.bat`（Windows）。

## Embedding 模型

默认 `BAAI/bge-m3`，首次使用时自动从 HuggingFace 下载并缓存（约 2.2GB，之后完全离线）。
本机访问 huggingface.co 受限时，任选其一：

```bash
# 方案 A：使用 HF 国内镜像（.env 中已默认配置 HF_ENDPOINT=https://hf-mirror.com）

# 方案 B：使用 ModelScope（国内，推荐）
.venv/Scripts/python.exe -m pip install modelscope
.venv/Scripts/python.exe -c "from modelscope import snapshot_download; snapshot_download('BAAI/bge-m3', local_dir='data/models/bge-m3')"
# 然后在 .env 中：EMBEDDING_MODEL_PATH=./data/models/bge-m3
```

也可在 `.env` 中直接配置本地路径：

```
EMBEDDING_MODEL_PATH=D:/models/bge-m3
EMBEDDING_DEVICE=auto     # auto / cpu / cuda
```

Embedding 模型懒加载（首次入库/检索时加载），如需启动即加载：`.env` 中设置 `EAGER_LOAD_EMBEDDING=true`（环境变量）。

Embedding 模型只负责中文语义向量化，与生成回答的大语言模型完全独立。

## 使用流程

1. 打开「模型管理」→ 添加你的模型 API Key（如 DeepSeek）→ 测试连接 → 设为默认
2. 打开「知识库」→ 新建知识库 → 拖拽上传中文工业 PDF（自动解析、切片、向量化）
3. 进入「智能问答」选择知识库与模型，提问例如：
   *"根据我上传的电机说明书，分析额定功率和额定电流的关系"*
4. Agent 自动调用 `knowledge_base_search`（必要时 `calculate_tool`），流式返回答案与来源引用
5. 重启服务后知识库、配置与对话历史均保留（data/ 目录持久化）

## API 一览

| 模块 | 接口 |
| --- | --- |
| 模型 | `POST/GET /api/models`，`PUT/DELETE /api/models/{id}`，`POST /api/models/{id}/test` |
| 知识库 | `POST/GET /api/knowledge-bases`，`DELETE /api/knowledge-bases/{id}`，`GET .../{id}/stats` |
| 文档 | `POST /api/documents/upload`（同步向量化），`GET /api/documents`，`DELETE /api/documents/{id}`，`POST .../{id}/reindex` |
| RAG | `POST /api/rag/search`（similarity / mmr / filter），`GET /api/rag/status` |
| Agent | `POST /api/agent/chat`（SSE：`message_start / agent_thinking / tool_start / tool_result / message_chunk / source_reference / message_end / error`） |
| 对话 | `GET/DELETE /api/conversations[/{id}]` |

## 测试

```bash
.venv/Scripts/python.exe -m pytest tests/ -v
```

- 离线单元测试：PDF 解析、中文切片、计算器工具、API Key 加密脱敏等（`tests/test_*.py`）
- API 连通性测试（`tests/test_api_live.py`）：模型列表、RAG 检索、空查询参数校验；需后端运行中，未启动时自动跳过

## 隐私说明

所有文件、向量、配置仅存本地 `data/`。调用外部大模型时检索片段会发送给对应提供商；
如需完全本地运行，请用 Ollama 接入本地开源模型（Embedding 始终本地）。

## 已知限制

- 扫描版 PDF 会明确提示需 OCR，OCR 接入点已预留（`pdf_parser` 的 `needs_ocr` 标记 + 文档状态），当前版本未内置 OCR 引擎
- Reranker / Hybrid（BM25+向量）检索为预留扩展，当前实现相似度与 MMR 两种
- 前端需 Node.js 构建；本机若未安装 Node，可仅运行后端并通过 /docs 调试 API
