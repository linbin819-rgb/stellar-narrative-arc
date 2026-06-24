# MEMORY.md — 后端工程师

## 进行中（暂无）

## Bug 队列

### BUG-004 + BUG-001 干预面板保存失败 + 生成章节 500（2026-06-10 最终定位）
- **优先级：** P1
- **现象：**
  1. 干预面板调整角色保存无效（显示✓但未落库）
  2. 点击「生成章节」→ API error: 500
  3. 任何 tick/chapter 操作都 500
- **根因（三层）：**
  1. **前端：** `InterventionPanel.tsx` 发送 `{"personality": sliderValues}` 嵌套格式，后端 `AdjustCharacterRequest` 期望扁平字段 → 静默丢弃
  2. **模型缺失列：** `orchestrator.py:124` 使用 `Character.entry_tick <= tick` 过滤，但 `Character` 模型没有 `entry_tick` 列 → `AttributeError`
  3. **LLM 参数兼容：** `narrative.py` 中 `client.chat(..., timeout=60)` 是无效参数 → TypeError
- **修复：**
  1. **前端：** `InterventionPanel.tsx` 改为扁平 `JSON.stringify(sliderValues)`
  2. **模型：** `character.py` 新增 `entry_tick = Column(Integer, default=0, nullable=False)`
  3. **数据库：** `ALTER TABLE characters ADD COLUMN IF NOT EXISTS entry_tick INTEGER DEFAULT 0 NOT NULL`
  4. **后端：** `narrative.py` 移除 `timeout=` 参数
- **影响文件：**
  - 后端：`app/models/character.py`、`app/api/narrative.py`
  - 数据库：`characters` 表
  - 前端：`src/components/InterventionPanel/InterventionPanel.tsx`
- **教训：**
  - 模型字段与 API 请求/查询必须三方对齐（model → schema → query）
  - 新增 SQLAlchemy 列后必须执行数据库迁移
  - `uvicorn --reload` 不保证模型变更的热加载，建议重启

### BUG-004b 重启后端后 generate-chapter 仍 500（2026-06-10 09:54 修复）
- **优先级：** P1
- **现象：** 后端已重启，POST /generate-chapter 仍然返回 500
- **根因：** `app/api/narrative.py` 中 `generate_chapter()` 函数体内存在多个 `from ... import` 语句，Python 将其视为局部变量声明
- **修复：** 删除函数体内所有重复的 `from ... import X`；修正空事件时的早返回
- **教训：** Python 函数体内的 `from ... import` 无论是否在可达路径中，都会将名字标记为局部变量

### BUG-005 batch_size=0 无新事件时自动回退跑 tick（2026-06-10 修复）
- **优先级：** P2
- **状态：** ✅ 已修复
- **现象：** 用户点「生成章节」显示"世界已暂停或无事件生成"
- **根因：** 前端发 `batch_size: 0` → 后端只查已有 events 不生成新 tick → 如果上章之后没有新事件（九尾世界 tick=26, last_chapter end_tick=26）→ `all_events` 为空 → 返回空章节
- **修复：** `narrative.py` 的 `generate_chapter()` 中 `batch_size == 0` 分支：如果查不到新事件，自动回退运行 10 个 tick 再生成章节
- **影响文件：** `app/api/narrative.py`

### BUG-007 ~ BUG-011 事件流质量修复（2026-06-10）
- **优先级：** P2
- **状态：** ✅ 已修复

### BUG-007 🔴 事件重复
- **现象：** 同一段对话/动作在相邻 tick 中完全重复或近重复
- **根因：** LLM 对不同角色生成了内容几乎一样的 decision，同一 tick 内全部写入 events
- **修复：** `orchestrator.py` 新增 `_deduplicate_events()` 方法：将新事件 summary 与上一 tick 所有 events 做词重叠相似度计算，相似度>80%则跳过
- **新增方法：** `Orchestrator._text_similarity()`（静态方法，基于 `re.findall` 词集 Jaccard）、`Orchestrator._deduplicate_events()`（比较 vs `self._last_tick_events[world_id]`）
- **新字段：** `Orchestrator._last_tick_events`（`dict[uuid.UUID, list[str]]`，每 tick 存储后更新）

### BUG-008 🟡 同场景事件未合并
- **现象：** 三人对峙等连续对话被拆成多条独立事件
- **修复：** `orchestrator.py` 新增 `_merge_dialogue_events()` 方法：在 `events_data` 中检测相似度>0.35 的事件对，合并成 `dialogue_scene` 类型复合事件
- **新增方法：** `Orchestrator._merge_dialogue_events()`（静态方法，按词重叠相似度分组 → 合并 summary/content/importance）

### BUG-009 🟡 重要性评级虚设
- **现象：** 80%+事件都是 ★★★★★，无区分度
- **根因：** `CHARACTER_DECISION_PROMPT` 中 `importance` 字段仅写 "1-5的整数"，无约束
- **修复：** `prompts.py` 中 `importance` 字段改为带分类规则的提示：1=日常琐事, 2=普通行动, 3=角色抉择, 4=关键事件, 5=重大转折。强制大部分事件≤3

### BUG-010 🟡 事件排序混乱
- **现象：** T1 事件出现在文档末尾
- **根因：** `generate_chapter` 中 `batch_size>0` 时事件按 `run_tick` 返回顺序（角色随机），未按 tick 排序
- **修复：** 
  1. `api/narrative.py` 的 `generate_chapter()`：查询 `ORDER BY Event.tick.asc(), Event.created_at.asc()`（显式 ASC）
  2. 生成章节前 `all_events.sort(key=lambda e: e.get("tick", 0))` 确保排序

### BUG-011 🟢 章节生成质量
- **现象：** 引擎生成的第一章需要大量人工改写才能成文
- **修复：** 
  1. `CHAPTER_GENERATION_PROMPT`：新增写作要求第8条「场景整合」——要求 LLM 将同时间同地点的多个事件整合成连贯场景描写
  2. `ANTI_DETECTION_REWRITE_PROMPT`：新增原则八「对话停顿感与节奏」、核心铁律第4条「篇幅延伸30-50%」、增强原则一（指定400-600字插入内心独白间隔）、增强原则四（更多对话+动作示例）
- **影响文件：** `app/llm/prompts.py`
### BUG-002 章节标题没有名字
- **状态：** ✅ 已修复
### BUG-001 生成章节 500
- **状态：** 🟡 等待用户反馈

## 已完成

### Phase 2 全部（2026-06-09）
P2-1 冲突系统 / P2-2 目标系统 / P2-3 记忆升级 / P2-4 情感系统
P2-5 故事主线 / P2-6a 干预 API / P2-8 一致性检查 / P2-9a WebSocket

### 代码规范修复（2026-06-10）

**1. 清理函数体内局部 import**
扫描 `app/api/` 和 `app/engine/` 下所有 .py 文件，将非必要的函数内 `from ... import ...` 全部提升到文件顶部。保留 `app/api/narrative.py` 中 `get_orchestrator()` 内的 `from app.main import orchestrator`（避免循环依赖）。
涉及文件：narrative.py, intervention.py, conflicts.py, settings.py, worlds.py, orchestrator.py, plot.py, world.py, goals.py

**2. 统一 orchestrator 引用方式**
- 创建 `app/dependencies.py`：提供 `get_orchestrator(request)` 依赖注入函数
- API 层统一通过 `Depends(get_orchestrator)` 或 `request.app.state.orchestrator` 获取实例
- 移除所有 `from app.main import orchestrator` 直接引用

**3. 建立 Alembic 迁移机制**
- 修复 `alembic.ini` 的 `script_location` 指向 `alembic/` 目录
- 创建 `alembic/env.py`：支持 async SQLAlchemy（asyncpg），懒加载避免 import 时创建引擎
- 创建 `alembic/script.py.mako` 模板
- 生成 `alembic/versions/0001_initial_baseline.py`：基线迁移，包含 5 张表
- 创建 `alembic/MIGRATION.md`：迁移操作指南
- 数据库已 stamp 为 `0001`（head），`alembic check` 通过

## 踩过的坑
- ChromaDB httpx 502 → 改用 requests 直连
- Python 3.14 无法装 chromadb 0.4.24 → 用 v2 API adapter
- main.py 变量覆盖 → from app.api import settings 改为 from app.api.settings import router
- venv 路径硬编码 → 目录从 backend 改名 后端 后需用 python -m uvicorn
- 函数体内 `from ... import` 导致 `UnboundLocalError` → 生产代码不要用函数内 import
- Alembic 在 async SQLAlchemy 下的 env.py 需要懒加载，避免 import `app.database` 时触发 asyncpg 引擎创建
