# MEMORY.md — 前端工程师

## 代码规范修复记录

### RFAC-001 API 客户端统一化 & 类型收紧（2026-06-10）
- **内容：**
  1. **TickControl 改用统一 API 客户端**
     - `TickControl.tsx` 中「生成章节」按钮原用裸 `fetch()` 调 `/api/v1/worlds/:id/generate-chapter`
     - 在 `client.ts` 新增 `api.generateChapter(worldId, data, signal?)` 方法，支持 AbortSignal
     - TickControl 改为 `api.generateChapter()` 调用，保持 60s 超时和错误提示逻辑
  2. **TypeScript 类型收紧**
     - `client.ts` 全 `any` 替换为具体类型（`World`, `Character`, `Chapter`, `Event`, `TickResult`, `Archetype`, `ArchetypePreset`）
     - 新增请求/响应类型：`CreateWorldRequest`、`UpdateWorldRequest`、`CreateCharacterRequest`、`UpdateCharacterRequest`、`GenerateChapterRequest`、`GenerateChapterResponse`、`TickBatchRequest`
     - 对齐 `Character` 类型缺少的 `model_provider` 字段和 `goals`/`secrets`/`abilities` 类型（从 `string[]` → `unknown[]`）
- **影响文件：**
  - `前端/src/types/index.ts` — 新增 request 类型，对齐 Character
  - `前端/src/api/client.ts` — 全类型替换，新增 generateChapter
  - `前端/src/components/TickControl.tsx` — 替换 fetch → api.generateChapter
- **验证：** ✅ `npx tsc --noEmit` 无新增错误（仅预存错误）

## Bug 修复记录

### BUG-006 干预面板切Tab后调整状态重置（2026-06-10）

### BUG-006 v3 切换角色后值被重置（2026-06-10）
- **现象：** 调整角色保存成功 → 切到另一个角色 → 切回来 → 值变回保存前的旧值
- **根因：** `handleAdjust` 保存成功后调用 `loadCharacters(worldId)` 异步全量刷新 characters 数组。该异步请求可能在用户切角色后发现数据竞争 — 用户已经切换到角色B查看其值，`loadCharacters` 完成后覆盖了整个 characters 数组，而 save 时 `sliderValues` 仍然是角色A的旧快照，导致角色B的值被错误覆盖
- **修复：** 保存成功后不再抛异步请求，改为直接同步更新 Zustand store：
  1. `gameStore.ts` 新增 `updateCharacterInStore(charId, partial)` 方法，直接 `set()` 遍历 `characters` 映射替换对应角色
  2. `InterventionPanel.tsx` 从 `useGameStore()` 解构 `updateCharacterInStore`，在 `handleAdjust` 成功后调用取代 `loadCharacters(worldId)`
- **影响文件：**
  - `前端/src/store/gameStore.ts` — 新增 `updateCharacterInStore` 方法和 interface 签名
  - `前端/src/components/InterventionPanel/InterventionPanel.tsx` — handleAdjust 成功分支改用同步 store 更新
- **验证：** ✅ 保存后立即切角色再切回来，值保持不变（同步更新，无竞态）

### BUG-006 干预面板切Tab后调整状态重置（2026-06-10）
- **现象：** 在作者干预面板「调整角色」中选角色、调滑块 → 切到其他 tab（如「注入事件」）→ 再切回「调整角色」→ 角色和滑块恢复初始
- **根因：** `WorldBuilder.tsx` 的 tab 内容使用 `{activeTab === "story" && <StoryViewer />}` 条件渲染，切换 tab 时 StoryViewer（及子 InterventionPanel）被**卸载重新挂载**，所有 useState 状态丢失。不是 InterventionPanel 内部状态管理的问题。
- **修复方案（双重）：**
  1. **WorldBuilder 改用 CSS hide/show：** tab 内容改用 `<div className={activeTab === "story" ? "" : "hidden"}>` 包裹，确保组件树保持挂载，useState 状态保留。适用于所有 4 个 tab。
  2. **去除 StoryViewer 重复 WebSocket：** `WorldBuilder` 已有 `useWebSocket` → 事件通过 Zustand store 共享 → `StoryViewer` 的 `useWebSocket` 冗余，且 CSS 方式下会创建重复连接 → 移除
- **影响文件：**
  - `前端/src/pages/WorldBuilder.tsx` — tab 内容从 `&&` 条件渲染改为 CSS hide/show
  - `前端/src/pages/StoryViewer.tsx` — 删除 `useWebSocket` 导入和调用（WorldBuilder 已有冗余连接）
- **验证：** ✅ `npx tsc --noEmit` 无新增错误（仅存预存错误，与此无关）

### BUG-004 作者干预面板「调整角色」保存无效（2026-06-10）
- **根因：** `InterventionPanel.tsx` 中 `handleAdjust` 发送的请求 body 格式错误：
  ```ts
  // ❌ 错误：嵌套在 personality 下
  body: JSON.stringify({ personality: sliderValues })
  // → 后端收到 {"personality": {"openness": 0.5, ...}}
  // → 后端 AdjustCharacterRequest 不认识 "personality" 字段
  // → 静默忽略，返回 200 OK 但 updated_fields 为空
  ```
- **修复：** 改为扁平发送：
  ```ts
  // ✅ 正确：直接传 sliderValues
  body: JSON.stringify(sliderValues)
  // → 后端收到 {"openness": 0.5, "extraversion": 0.5, ...}
  ```
- **影响文件：** `前端/src/components/InterventionPanel/InterventionPanel.tsx`
- **影响范围：** 前端 vs 后端字段名必须对齐——Pydantic 模型用 `exclude_unset=True` 不认识的 key 会被丢弃
- **验证状态：** ✅ 已验证通过
  - 源文件 `InterventionPanel.tsx` 已确认修改正确
  - Vite dev server (port 5173, PID 12316) 运行中，HMR 已加载修改
  - TypeScript 编译无新增错误（仅存在预存错误，与此文件无关）
  - Vite 转换后的模块确认 `JSON.stringify(sliderValues)` 扁平格式生效
  - 后端已验证：generate-chapter 200 OK, tick 200 OK
