# ⭐ 星穹叙事弧 (Stellar Narrative Arc)

> **LLM驱动的多Agent自主叙事引擎** — 角色拥有独立人格、记忆和情感，在Tick循环中自主决策、互动、演化，自动编织长篇叙事。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109%2B-009688)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB)](https://react.dev/)
[![D3.js](https://img.shields.io/badge/D3.js-Force%20Graph-orange)](https://d3js.org/)

---

## 🎯 项目定位

星穹叙事弧是一个**多Agent自主叙事模拟引擎**。不同于传统的AI写作工具（按指令生成文本），这里的角色拥有独立人格模型，在一个虚拟世界中自主感知、决策、互动，系统将这些互动编织成连贯的叙事章节。

**核心理念：** 不是「帮人写故事」，而是「创造一个能让故事自己长出来的世界」。

---

## ✨ 核心特性

| 特性 | 说明 | 状态 |
|:----|:-----|:----:|
| 🧠 **大五人格模型** | 角色基于OCEAN模型做行为加权计算，不同性格产生差异化行为 | ✅ |
| 🔄 **Tick循环引擎** | 环境感知→场景评估→LLM意图生成→人格权重裁决→行为执行→记忆更新 | ✅ |
| 💭 **三层记忆体系** | 短期（当前场景）/ 长期（语义检索）/ 核心（角色基础设定），ChromaDB支撑 | ✅ |
| ❤️ **三维关系模型** | 好感度/信任度/敬畏度，驱动联盟、背叛等动态剧情 | ✅ |
| 🎬 **叙事仲裁引擎** | 事件采集→冲突检测→LLM剧情裁决→因果链推理→章节文本自动生成 | ✅ |
| 🌐 **实时推送** | WebSocket实时推送Tick事件，前端D3.js力导向星图可视化角色关系 | ✅ |
| 🔧 **人机协同** | 支持人工干预：事件注入、角色情绪调节、叙事方向引导 | ✅ |
| 🌍 **国际化** | 中/英双语界面+双语AI生成支持 | ✅ |
| 🎭 **角色原型系统** | 预置多角色原型（枭雄/学者/隐士/将领等），快速构建差异化角色 | ✅ |
| 🤖 **多模型路由** | 混合模型分流（Claude负责叙事生成、DeepSeek负责角色决策），成本优化 | ✅ |

---

## 🏗️ 架构概览

```
                    ┌──────────────────┐
                    │    Frontend      │  React 19 + TypeScript + Tailwind + D3.js
                    │   (port 5173)    │
                    └────────┬─────────┘
                             │ /api, /ws
                    ┌────────▼─────────┐
                    │    Backend       │  FastAPI + SQLAlchemy (async)
                    │   (port 8000)    │
                    └──┬──────────┬────┘
                       │          │
              ┌────────▼──┐  ┌───▼────────┐
              │ PostgreSQL │  │  ChromaDB  │
              │ (port 5432)│  │ (port 8001)│
              └────────────┘  └────────────┘
```

### 引擎工作流

```
   Tick N
     │
     ├─ 1. 环境感知 ────────── 收集所有角色的当前状态与环境信息
     ├─ 2. 场景评估 ────────── LLM评估当前局势，识别可能的互动机会
     ├─ 3. 意图生成 ────────── 每个角色基于人格+记忆+关系生成行为意图
     ├─ 4. 人格权重裁决 ────── OCEAN模型对意图进行加权/抑制
     ├─ 5. 冲突检测 ────────── 检测多个角色行为之间的冲突点
     ├─ 6. 行为执行 ────────── 执行角色行为，生成事件
     ├─ 7. 记忆更新 ────────── 将事件存入记忆系统（短期→长期→核心）
     ├─ 8. 关系更新 ────────── 根据事件更新角色间三维关系值
     └─ 9. 叙事生成 ────────── （每N个Tick）将事件编织为章节文本
```

---

## 🚀 快速启动

### 前提条件

- Docker & Docker Compose（推荐，一键启动所有服务）
- Python 3.11+（本地开发用）
- Node.js 20+（前端开发用）
- 至少一个LLM的API Key：DeepSeek / OpenAI / Gemini

### Docker 启动（推荐）

```bash
# 1. 克隆仓库
git clone https://github.com/你的用户名/stellar-narrative-arc.git
cd stellar-narrative-arc

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 API Key

# 3. 启动所有服务
docker compose up --build

# 4. 打开浏览器
open http://localhost:5173
```

### 本地开发

**后端：**

```bash
cd 后端
python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

# 启动后端（需要先启动 PostgreSQL 和 ChromaDB）
set PYTHONPATH=%CD%    # Windows
# export PYTHONPATH=$PWD  # Mac/Linux
uvicorn app.main:app --reload --port 8000
```

**前端：**

```bash
cd 前端
npm install
npm run dev
# → http://localhost:5173/renovel
```

---

## 📖 API 文档

启动后端后访问 `http://localhost:8000/docs` 查看 Swagger UI。

### 核心端点

| 方法 | 路径 | 说明 |
|:----|:-----|:-----|
| `GET` | `/health` | 健康检查 |
| `GET` | `/api/v1/worlds` | 世界列表 |
| `POST` | `/api/v1/worlds` | 创建世界 |
| `GET` | `/api/v1/worlds/{id}` | 世界详情 |
| `GET` | `/api/v1/worlds/{id}/characters` | 角色列表 |
| `POST` | `/api/v1/worlds/{id}/characters` | 创建角色 |
| `POST` | `/api/v1/worlds/{id}/tick` | 执行一个Tick |
| `POST` | `/api/v1/worlds/{id}/tick/batch` | 批量执行N个Tick |
| `GET` | `/api/v1/worlds/{id}/events` | 事件流 |
| `GET` | `/api/v1/worlds/{id}/chapters` | 章节列表 |
| `WS` | `/ws/{world_id}` | WebSocket实时推送 |

---

## 📁 项目结构

```
星穹叙事弧/
├── 后端/                     # Python FastAPI 后端
│   ├── app/
│   │   ├── main.py          # FastAPI 入口
│   │   ├── config.py        # Pydantic 配置
│   │   ├── database.py      # 异步 SQLAlchemy 引擎
│   │   ├── api/             # API 路由（8个模块）
│   │   │   ├── characters.py
│   │   │   ├── conflicts.py
│   │   │   ├── goals.py
│   │   │   ├── intervention.py
│   │   │   ├── narrative.py
│   │   │   ├── plot.py
│   │   │   ├── settings.py
│   │   │   └── worlds.py
│   │   ├── engine/          # 核心叙事引擎（12个模块）
│   │   │   ├── orchestrator.py  # Tick循环调度器
│   │   │   ├── personality.py   # OCEAN人格模型
│   │   │   ├── emotion.py       # 情感VAD模型
│   │   │   ├── memory.py        # 三层记忆系统
│   │   │   ├── relationship.py  # 三维关系模型
│   │   │   ├── conflict.py      # 冲突检测仲裁
│   │   │   ├── narrative.py     # 章节文本生成
│   │   │   ├── plot.py          # 事件采集与推理
│   │   │   ├── goals.py         # 角色目标系统
│   │   │   ├── agent.py         # 角色Agent
│   │   │   ├── archetypes.py    # 角色原型系统
│   │   │   └── consistency.py   # 一致性校验
│   │   ├── llm/             # LLM 客户端 + Prompt + 路由
│   │   ├── models/          # SQLAlchemy ORM 模型
│   │   ├── schemas/         # Pydantic 数据模型
│   │   ├── vector/          # ChromaDB 向量存储
│   │   └── i18n/            # 国际化翻译
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── alembic.ini
├── 前端/                     # React + TypeScript 前端
│   ├── src/
│   │   ├── pages/           # 路由页面
│   │   ├── components/      # UI 组件
│   │   │   ├── StarMap/     # D3.js力导向星图
│   │   │   ├── Timeline/    # 时间轴
│   │   │   └── ...
│   │   ├── hooks/           # WebSocket + 游戏循环 Hooks
│   │   ├── store/           # Zustand 状态管理
│   │   ├── api/             # API 客户端
│   │   └── types/           # TypeScript 类型定义
│   ├── Dockerfile
│   └── package.json
├── _roles/                   # AI Agent 角色定义（产品/前端/后端/测试/项目经理）
├── docs/                     # 文档
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🛠️ 技术栈

### 后端
| 技术 | 用途 |
|:-----|:-----|
| FastAPI + Uvicorn | Web框架 |
| SQLAlchemy 2.0 (async) | ORM |
| PostgreSQL 16 | 主数据库 |
| ChromaDB | 向量数据库（语义记忆检索） |
| OpenAI SDK | LLM 调用（DeepSeek / OpenAI / Gemini） |
| Alembic | 数据库迁移 |
| WebSockets | 实时推送 |

### 前端
| 技术 | 用途 |
|:-----|:-----|
| React 19 + TypeScript | UI框架 |
| Vite 5 | 构建工具 |
| Tailwind CSS | 样式 |
| D3.js | 力导向星图可视化 |
| Zustand | 状态管理 |
| React Router DOM v7 | 路由 |
| i18n | 国际化（中/英） |

---

## 🧪 当前状态

- ✅ Phase 1 MVP — 核心叙事引擎可用（8/10项完成）
- ⏳ ChromaDB 记忆检索深度集成进行中
- ⏳ 引擎模块整合优化进行中
- 📋 Phase 2 规划：多人协作模式 / 强化学习调优 / 商业API

---

## 🤝 贡献

欢迎贡献！参见 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

## 📄 许可

[MIT License](LICENSE)

---

## 🌟 星穹叙事弧 诞生记

这个项目起源于一个简单的想法：如果让AI角色拥有真实的人格和记忆，把它们放进一个世界，故事会不会自己长出来？

2026年春，从一行Python代码开始，逐渐生长为一个拥有12个引擎模块、8个API端点、5000+行TypeScript的全栈系统。角色之间已经生成了超过1500个交互事件、形成了50余个章节的长篇叙事。

这不是一个产品，是一个实验。实验的问题是：**当角色拥有灵魂，故事还需要作者吗？**
