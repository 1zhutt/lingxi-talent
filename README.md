# 灵犀人才 · AI 简历筛选与人才匹配平台

灵犀人才 是一个**本地运行的 AI 原生招聘辅助平台**。它把「看简历 → 打分 → 说清楚为什么 → 推进流程」整条招聘链路串成一条可追溯的工作流：HR 上传简历后，系统自动解析结构化信息、生成人才画像、按岗位逐项打分并给出匹配理由，随后可在面试看板中推进候选人状态并完成智能测评。

项目强调三件事：**打分有理由、结果能追溯、AI 挂了不中断**。简历数据、模型推理和业务数据默认全部留在本机，不经过外部 SaaS；没有配置 Ollama 时，可切换为纯规则引擎，主链路依然可以完整演示。

> 当前版本：v1.0（2026-11，MVP / 演示级）  
> 形态：FastAPI 后端 + React 单页前端，SQLite 起步（可切 MySQL），单机部署

---

## 功能特性

| 模块 | 说明 |
| --- | --- |
| 简历上传与解析 | 支持 PDF / DOCX / TXT；上传后进入进程内异步队列，不阻塞页面 |
| 人才画像 | 自动抽取技能与标签，生成六维能力雷达（技术深度、工程实践、沟通协作、学习潜力、业务理解、领导力）及优劣势建议 |
| 岗位配置 | 配置学历、年限、必选技能、加分技能、权重与合格线 |
| AI 匹配 | 0–100 分匹配结果，逐项给出「为什么通过 / 为什么不通过」的可解释理由 |
| 候选人对比 | 多人同屏对比，结合雷达图给出 AI 解读 |
| 面试流程看板 | 五状态推进候选人流程，结果可追溯 |
| 智能测评 | 按岗位生成题目，答题后自动回写六维评分 |
| 语义检索 | 基于 numpy 内存余弦相似度；Ollama 不可用时自动回落 HashEmbeddings |
| AI 调用监控 | 记录每次 Agent 调用的模型、耗时、状态与降级原因 |
| Agent 中心 | 展示各 Agent 的用途与运行状态（部分为演示数据） |

整体链路：

```text
批量上传简历 → 异步解析 → 人才画像（标签 / 六维雷达 / 向量）
                              ↓
                     岗位配置 + AI 逐项打分
                              ↓
        匹配名单 → 候选人对比 → 面试流程看板 → 智能测评 → 复盘
```

---

## 界面预览

| 工作台 | 简历库 |
| --- | --- |
| ![工作台](docs/screenshots/shot01_dashboard.jpg) | ![简历库](docs/screenshots/shot02_resumes.jpg) |

| 岗位匹配 | 面试流程 |
| --- | --- |
| ![匹配](docs/screenshots/shot05_matching.jpg) | ![流程](docs/screenshots/shot06_pipeline.jpg) |

更多截图见 [`docs/screenshots`](docs/screenshots)。

---

## 技术栈

| 层 | 选型 |
| --- | --- |
| 前端 | React 18 + Vite 5 + Ant Design 5 + ECharts 5 |
| 后端 | FastAPI ≥ 0.115 + SQLAlchemy 2.0 + Pydantic v2 |
| AI | LangChain + langchain-ollama，Ollama（qwen2.5:7b-instruct / bge-m3） |
| 降级 | 规则引擎（正则、技能词典、启发式打分），与 LangChain Runnable 同接口 |
| 数据库 | SQLite（开发默认）/ MySQL 8（修改连接串即可切换） |
| 向量检索 | numpy 内存余弦相似度，替代 Milvus / Faiss |
| 异步任务 | asyncio 进程内队列，任务状态持久化到数据库，重启可恢复 |
| 鉴权 | JWT（PyJWT + bcrypt），单角色演示账号 |

架构分层：`Controller（FastAPI Router）→ Service（业务规则）→ Agent（LangChain / 规则降级）→ Model（SQLAlchemy ORM）`。Controller 只做校验与封装，业务规则集中在 Service，需要「动脑」的环节统一走 Agent，便于替换模型而不改业务代码。

---

## 项目结构

```text
lingxi-talent/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI 路由（简历、画像、岗位、匹配、测评、监控等）
│   │   ├── services/     # 业务逻辑：解析、画像、匹配、测评、检索
│   │   ├── agent/        # LangChain Agent、Prompt、规则降级实现
│   │   ├── models/       # SQLAlchemy ORM 模型
│   │   ├── schemas/      # Pydantic 请求 / 响应模型
│   │   ├── core/         # 响应封装、鉴权、分页、数据库迁移
│   │   ├── task/         # 进程内异步任务队列与处理器
│   │   └── database.py   # 数据库引擎与 Session
│   ├── seed/             # 标签、岗位、题库等幂等种子数据
│   ├── scripts/          # 冒烟测试与数据生成脚本
│   ├── tests/            # pytest 测试
│   ├── .env.example      # 环境变量示例（复制为 .env 后使用）
│   └── requirements.txt  # Python 依赖
├── frontend/
│   ├── src/pages/        # 登录、简历、画像、岗位、匹配、流程、测评、监控等页面
│   ├── src/components/   # 雷达图、解读面板、统计卡等通用组件
│   ├── src/api/          # Axios 封装与接口调用
│   └── vite.config.js    # 开发代理：/api → http://127.0.0.1:8000
└── docs/                 # 需求 / 架构 / 数据库 / 接口 / 总结 / 截图
```

---

## 快速开始

### 环境要求

- Python 3.10+（项目在 Python 3.13 上验证过）
- Node.js 18+
- 可选：Ollama（仅在使用真实大模型时需要）

### 1. 启动后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

后端启动时会建表、灌入种子数据并启动解析队列。示例配置默认使用 `AI_MODE=rule`，无需 GPU 或 Ollama 即可跑通全流程。

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>，使用默认演示账号登录：

- 用户名：`hr`
- 密码：`hr123456`

接口文档（FastAPI 自动生成）在 <http://127.0.0.1:8000/docs>。

### 3.（可选）切换到真实大模型

```bash
ollama serve
ollama pull qwen2.5:7b-instruct
ollama pull bge-m3
```

然后把 `backend/.env` 中的 `AI_MODE` 改为 `ollama`。模型不可达时，Agent 会在重试后自动降级为规则实现；Embedding 也会回落到本地 HashEmbeddings，因此不会影响主流程。

---

## 环境变量

配置从 `backend/.env` 读取；数据库和上传目录的相对路径以 `backend/` 为工作目录。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `AI_MODE` | `rule` | `rule` = 规则引擎；`ollama` = 本地大模型 |
| `DATABASE_URL` | `sqlite:///./data/app.db` | 数据库连接串，可换为 MySQL |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 服务地址 |
| `LLM_MODEL` | `qwen2.5:7b-instruct` | 对话模型名 |
| `EMBED_MODEL` | `bge-m3` | 向量模型名 |
| `UPLOAD_DIR` | `storage/uploads` | 简历上传落盘目录 |
| `MAX_UPLOAD_MB` | `20` | 单文件上传上限（MB） |
| `JWT_SECRET` | 见 `.env.example` | JWT 签名密钥，**部署前务必替换** |
| `JWT_EXPIRE_HOURS` | `24` | Token 有效期（小时） |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | `hr` / `hr123456` | 首次启动自动创建的演示账号 |

---

## 测试

```bash
cd backend
pytest -q
```

测试固定使用规则模式与内存 SQLite，不依赖 GPU、不污染开发数据库。

---

## 安全与已知边界

- 本项目是单机 MVP，鉴权为单角色演示账号，**没有多租户与 RBAC**；不适合直接暴露到公网。
- `.env.example` 中的密钥和账号仅用于本地演示；真实部署请更换 `JWT_SECRET` 与默认密码。
- 上传的简历存放在 `backend/storage/uploads/`，数据库与上传目录均已加入 `.gitignore`，不会被提交。
- SQLite 新增列通过 `app/core/migration.py` 在启动时幂等补齐；数据量或并发上升后建议切换 MySQL。
- 智能测评、Agent 中心的部分展示为演示数据，可按 docs 中的设计继续扩展。

---

## 相关文档

- [项目总结](docs/项目总结.md)
- [需求文档](docs/需求文档.md)
- [架构设计](docs/架构设计.md)
- [数据库设计](docs/数据库设计.md)
- [接口设计](docs/接口设计.md)
- [功能演示（图文）](docs/功能演示_图文.md)

## 许可证

项目尚未指定开源许可证。上传到 GitHub 前，请根据实际情况补充 `LICENSE` 文件。
