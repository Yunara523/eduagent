# EduAgent — 面向 IT 教育培训场景的多智能体教学辅助系统

基于 **LangChain + LangGraph + FastAPI + DeepSeek + Milvus + PostgreSQL + Vue 3** 的多 Agent 教学辅助系统，面向 IT 教育培训场景，提供课程智能问答、简历审查、试卷批改（规划中）和模拟面试（规划中）等能力。

本项目为本科毕业设计《面向 IT 教育培训场景的多智能体教学辅助系统设计与实现》的代码实现。

## 功能概览

当前代码已实现：

- **公共工程地基**：配置中心、结构化日志、异常体系、LLM Factory、三层兜底（重试 → Agent 降级 → 系统兜底）、JWT 认证与依赖注入
- **简历审查 Agent**（LangGraph 并行评审范式）
  - PyMuPDF 解析 PDF（含双栏布局处理）
  - LLM 结构化抽取简历信息
  - 六个维度并行评分：项目深度 0.30、技术匹配度 0.25、表达规范性 0.15、简历结构 0.15、量化程度 0.10、真实可信度 0.05
  - 问题诊断、综合评价、结果持久化；上传/查询/列表/删除接口
- **RAG 智能问答 Agent**（LangGraph 条件分支 + 记忆）
  - 离线知识库：PDF/Word/Markdown 读取 → 智能分块 → BGE-M3 稠密+稀疏嵌入 → Milvus
  - 在线检索：Hybrid 召回（WeightedRanker）→ BGE-Reranker 精排 Top-3 → 置信度路由
  - 意图分类（规则 → MiniLM → LLM）、HyDE、Multi-Query、多轮记忆与摘要压缩
  - 低置信度兜底：LLM 直答 / Tavily 联网搜索（MCP 工具），问题写入知识库待补充队列
  - 同步接口、SSE 流式接口、历史接口
- **统一应用入口与编排器（初步实现）**
  - 规则前置拦截（问候/感谢/告别/身份/能力询问等零 Token 回复）
  - LLM 6 类意图路由（qa / exam / resume / interview / multi_agent / clarify）
  - SSE 事件分发（routing_decision / progress / token / meta / guidance / pipeline_plan / done / error）
  - 单 Agent 直达与多 Agent 串联 Pipeline（求职全链路：简历审查 → 模拟面试）
- **Vue 3 前端**：登录、首页、智能问答、简历审查、统一 AI 助手、试卷/面试/教师端页面壳

> 说明：试卷批改 Agent、模拟面试 Agent 及对应后端接口尚在后续开发计划中；当前统一入口对这两类意图返回引导卡片。

## 技术栈

| 层次 | 技术 |
|---|---|
| 开发语言 | Python 3.11（目标版本） |
| Web 框架 | FastAPI、uvicorn、sse-starlette |
| Agent 框架 | LangChain 1.2.x、LangGraph 1.0.x、LangChain-OpenAI |
| 大模型 | DeepSeek（OpenAI 兼容接口，默认 `deepseek-chat`） |
| 向量数据库 | Milvus（Docker 部署；本地验证也可用 milvus-lite gRPC 服务） |
| 关系数据库 | PostgreSQL 15（SQLAlchemy 异步 + asyncpg） |
| 本地模型 | BGE-M3（嵌入）、BGE-Reranker（精排）、MiniLM-L6-v2（意图分类） |
| 工具协议 | MCP（知识库检索、Web 搜索）、Tavily / DuckDuckGo |
| 前端 | Vue 3 + Composition API、Element Plus、Pinia、Vue Router 4、Vite 5、Axios |
| 认证 | JWT（python-jose）+ bcrypt（passlib） |

## 项目结构

```text
gzai8_eduagent/
├── backend/
│   ├── main.py                 # FastAPI 应用入口（lifespan、CORS、路由、MCP 挂载）
│   ├── config.py               # 配置（读取 .env.local）
│   ├── dependencies.py         # 数据库会话与 JWT 鉴权依赖
│   ├── api/
│   │   ├── router.py           # 路由聚合
│   │   └── v1/                 # auth / resume / qa / unified_chat
│   ├── agents/
│   │   ├── resume/             # 简历审查 Agent（state / prompts / nodes / graph）
│   │   └── qa/                 # RAG 问答 Agent（state / prompts / nodes / graph）
│   ├── core/                   # llm_factory / retry / memory / knowledge_base / reranker / query_classifier / orchestrator
│   ├── db/migrations.py        # 启动时幂等迁移
│   └── mcp_code/               # 知识库 MCP、Web 搜索 MCP、MCP Client
├── scripts/
│   ├── init_pg_db.sql          # PostgreSQL 建表脚本（11 张表）
│   ├── init_milvus.py          # 创建 Milvus 集合与索引
│   ├── build_knowledge_base.py # 知识库构建流水线
│   └── seed_data.py            # 灌入测试账号
├── frontend/                   # Vue 3 前端
├── files/                      # 示例知识库文档与意图分类训练数据
├── review/                     # 语言/框架练习脚本
├── docker-compose.yml          # PostgreSQL + Milvus + etcd + MinIO + Attu
├── requirements.txt
├── .env.example                # 环境变量模板（复制为 .env.local 后填写）
└── README.md
```

## 快速开始

### 1. 环境准备

- Python 3.11（conda / venv）
- Node.js 18+
- Docker / Docker Compose（用于 PostgreSQL 与 Milvus）

```bash
conda create -n edu_agent python=3.11 -y
conda activate edu_agent
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env.local
```

编辑 `.env.local`，至少填写：

- `DB_USER` / `DB_PASSWORD` / `DB_NAME`
- `DEEPSEEK_API_KEY`（DeepSeek 或其他 OpenAI 兼容接口的 Key）
- `JWT_SECRET_KEY`
- 本地模型权重路径：`RERANKER_MODEL_PATH`、`BGE_M3_MODEL_PATH`、`CLASSIFIER_MODEL_PATH`（以及 `FINETUNED_CLASSIFIER_PATH`，默认 `models/my_minilm`）
- 可选：`TAVILY_API_KEY`（联网搜索；留空则使用 DuckDuckGo）

> `.env.local` 已被 `.gitignore` 忽略，请勿把真实密钥提交到仓库。

### 3. 启动基础设施

```bash
docker compose up -d
```

- PostgreSQL：`localhost:5433`（数据库 `eduagent`，首次启动自动执行 `scripts/init_pg_db.sql`）
- Milvus：`localhost:19531`

### 4. 初始化数据

```bash
python scripts/init_milvus.py
python scripts/build_knowledge_base.py
python scripts/seed_data.py
```

`seed_data.py` 会创建 4 个测试账号：`admin`、`teacher01`、`student01`、`student02`（密码见脚本输出，仅用于本地开发）。

### 5. 启动后端

```bash
# Windows 建议先设置 UTF-8 输出，避免 GBK 编码问题
set PYTHONIOENCODING=utf-8   # PowerShell: $env:PYTHONIOENCODING="utf-8"

python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

启动后可访问：

- 健康检查：`http://localhost:8000/health`
- Swagger 接口文档：`http://localhost:8000/docs`

### 6. 启动前端

```bash
cd frontend
npm install
# 如后端不在本机 8000 端口，请修改 frontend/.env.local 中的 VITE_API_BASE_URL
npm run dev
```

前端默认运行在 `http://localhost:3000`。

## 主要接口

| 模块 | 方法 | 路径 | 说明 |
|---|---|---|---|
| 认证 | POST | `/api/v1/auth/login` | 用户名/邮箱 + 密码登录，返回 JWT |
| 认证 | GET | `/api/v1/auth/me` | 获取当前用户信息 |
| 简历审查 | POST | `/api/v1/resume/upload` | 上传 PDF 简历（返回 202 与 `review_id`，后台异步审查） |
| 简历审查 | GET | `/api/v1/resume/reviews/{review_id}` | 查询审查状态与报告 |
| 简历审查 | GET | `/api/v1/resume/reviews` | 当前用户的历史审查列表 |
| 简历审查 | DELETE | `/api/v1/resume/reviews/{review_id}` | 删除审查记录 |
| 智能问答 | POST | `/api/v1/qa/chat` | 同步问答 |
| 智能问答 | POST | `/api/v1/qa/chat/stream` | SSE 流式问答 |
| 智能问答 | GET | `/api/v1/qa/sessions/{session_id}/history` | 会话历史 |
| 统一入口 | POST | `/api/v1/chat/stream` | 统一 AI 助手（意图路由 + SSE） |

## 数据库表

`scripts/init_pg_db.sql` 定义 11 张表：

`users`、`knowledge_pending_queue`、`exams`、`questions`、`scoring_points`、`exam_submissions`、`exam_reviews`、`resume_reviews`、`interview_questions`、`interview_sessions`、`qa_sessions`。

## 本地模型

项目不在仓库中提交模型权重，请自行准备并放到 `models/` 或通过环境变量指定路径：

- 嵌入模型：BGE-M3（`BAAI/bge-m3`）
- 精排模型：BGE-Reranker（`BAAI/bge-reranker-v2-m3` 或 `bge-reranker-large`）
- 意图分类基座：`all-MiniLM-L6-v2`；微调后的分类模型放在 `models/my_minilm`（可用 `QueryClassifier.train` + `files/training_data.jsonl` 训练）

## 文档、截图与实测记录

- `docs/screenshots/`：本地运行界面截图
  - `login.png`、`dashboard.png`：登录页、系统首页
  - `resume-upload.png`、`resume-report.png`：简历上传页、简历审查评分报告
  - `unified-assistant-pipeline.png`、`unified-assistant-routing.png`：统一助手多 Agent 协同计划、意图路由与引导
  - `api-docs.png`：后端 Swagger 接口文档
  - `qa-sse-issue.png`：智能问答页面实测（当前 SSE 未推送 token，回答正文未显示，属于已知问题）
- `docs/testing/本地运行实测记录.md`：2026-12-18 本地运行环境、接口测试、RAG 测试、简历审查测试、统一入口测试及发现的问题
- `docs/testing/raw-results/`：本地实测原始 JSON 结果
- `docs/thesis/`：毕业设计开题报告与中期报告（docx / pdf）

![系统首页](docs/screenshots/dashboard.png)

![统一助手多 Agent 协同计划](docs/screenshots/unified-assistant-pipeline.png)

![简历审查评分报告](docs/screenshots/resume-report.png)

![后端接口文档](docs/screenshots/api-docs.png)

## 安全说明


- 仓库中不包含 `.env.local`、真实 API Key、JWT 密钥、数据库密码、模型权重、`node_modules`、个人简历 PDF 等敏感或大体积文件。
- 首次运行前请根据自己的环境复制并填写 `.env.example`。
- 测试账号与示例数据仅用于本地开发演示。

## 许可证

本项目仅用于学习与毕业设计展示。
