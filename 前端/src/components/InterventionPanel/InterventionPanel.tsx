/** InterventionPanel – floating author control panel for real-time story intervention.

Phase 2-6b features:
  - Inject events: choose type, write description, send to backend
  - Adjust characters: select character, modify personality sliders, save
  - Lock chapters: toggle chapter lock state
  - Pause/resume tick simulation
  - View world state snapshot
*/

import { useEffect, useState, useCallback } from "react";
import { useGameStore } from "../../store/gameStore";

// ── Props ──────────────────────────────────────────────────────────

interface Props {
  worldId: string | undefined;
}

// ── Event types available for injection ────────────────────────────

const INJECTABLE_EVENTS = [
  { type: "conflict",    label: "冲突",      icon: "⚔" },
  { type: "discovery",   label: "发现",      icon: "💡" },
  { type: "socialise",   label: "社交",      icon: "💬" },
  { type: "victory",     label: "胜利",      icon: "🏆" },
  { type: "loss",        label: "失败",      icon: "💔" },
  { type: "betrayal",    label: "背叛",      icon: "🗡" },
  { type: "plot_advance", label: "主线推进", icon: "📖" },
];

// ── Personality trait labels ───────────────────────────────────────

const TRAITS = [
  { key: "openness",          label: "开放性" },
  { key: "conscientiousness", label: "尽责性" },
  { key: "extraversion",      label: "外向性" },
  { key: "agreeableness",     label: "宜人性" },
  { key: "neuroticism",       label: "神经质" },
];

// ── Component ──────────────────────────────────────────────────────

export default function InterventionPanel({ worldId }: Props) {
  const { characters, loadCharacters, updateCharacterInStore } = useGameStore();

  // Panel state
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<"inject" | "adjust" | "lock" | "pause">("inject");

  // Inject event form
  const [eventType, setEventType] = useState("conflict");
  const [eventDesc, setEventDesc] = useState("");
  const [eventTarget, setEventTarget] = useState("");
  const [eventImportance, setEventImportance] = useState(3);
  const [injecting, setInjecting] = useState(false);
  const [injectResult, setInjectResult] = useState("");

  // Adjust character form
  const [selectedCharId, setSelectedCharId] = useState("");
  const [sliderValues, setSliderValues] = useState<Record<string, number>>({
    openness: 0.5, conscientiousness: 0.5, extraversion: 0.5,
    agreeableness: 0.5, neuroticism: 0.5,
  });
  const [adjusting, setAdjusting] = useState(false);
  const [adjustResult, setAdjustResult] = useState("");

  // Chapter lock
  const [chapters, setChapters] = useState<any[]>([]);
  const [lockedChapters, setLockedChapters] = useState<Set<string>>(new Set());
  const [lockResult, setLockResult] = useState("");

  // Pause state
  const [isPaused, setIsPaused] = useState(false);
  const [pauseResult, setPauseResult] = useState("");

  // Load characters when world changes
  useEffect(() => {
    if (worldId) loadCharacters(worldId);
  }, [worldId, loadCharacters]);

  // Load chapters for lock tab — detect locked from [锁定] prefix
  useEffect(() => {
    if (!worldId || activeTab !== "lock") return;
    fetch(`/api/v1/worlds/${worldId}/chapters`)
      .then(r => r.json())
      .then(data => {
        setChapters(data || []);
        // Parse [锁定] prefix to populate locked set
        const locked = new Set<string>();
        (data || []).forEach((ch: any) => {
          if (ch.title && ch.title.startsWith("[锁定]")) {
            locked.add(ch.id);
          }
        });
        setLockedChapters(locked);
      })
      .catch(() => {});
  }, [worldId, activeTab]);

  // ── Inject event ────────────────────────────────────────────────

  const handleInject = useCallback(async () => {
    if (!worldId || !eventDesc.trim()) return;
    setInjecting(true);
    setInjectResult("");
    try {
      const res = await fetch(`/api/v1/worlds/${worldId}/inject-event`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          event_type: eventType,
          summary: eventDesc.trim(),
          importance: eventImportance,
          target_character: eventTarget || undefined,
        }),
      });
      if (res.ok) {
        const result = await res.json();
        setInjectResult(`✅ 已注入 [${result.event_type}] T${result.tick}: ${result.summary.slice(0, 30)}`);
        setEventDesc("");
      } else {
        const err = await res.text();
        setInjectResult(`❌ ${err.slice(0, 80)}`);
      }
    } catch (e) {
      setInjectResult("❌ 网络错误");
    } finally {
      setInjecting(false);
    }
  }, [worldId, eventType, eventDesc, eventTarget, eventImportance]);

  // ── Adjust character ────────────────────────────────────────────

  const handleSelectChar = useCallback((charId: string) => {
    setSelectedCharId(charId);
    const char = characters?.find((c: any) => c.id === charId);
    if (char) {
      setSliderValues({
        openness: char.openness ?? 0.5,
        conscientiousness: char.conscientiousness ?? 0.5,
        extraversion: char.extraversion ?? 0.5,
        agreeableness: char.agreeableness ?? 0.5,
        neuroticism: char.neuroticism ?? 0.5,
        entry_tick: char.entry_tick ?? 0,
      });
    }
  }, [characters]);

  const handleSliderChange = (trait: string, value: number) => {
    setSliderValues(prev => ({ ...prev, [trait]: value }));
  };

  const handleAdjust = useCallback(async () => {
    if (!worldId || !selectedCharId) return;
    setAdjusting(true);
    setAdjustResult("");
    try {
      const res = await fetch(`/api/v1/worlds/${worldId}/characters/${selectedCharId}/adjust`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(sliderValues),
      });
      if (res.ok) {
        setAdjustResult("✅ 角色参数已更新");
        updateCharacterInStore(selectedCharId, sliderValues); // Directly sync store without async reload
      } else {
        const err = await res.text();
        setAdjustResult(`❌ ${err.slice(0, 80)}`);
      }
    } catch {
      setAdjustResult("❌ 网络错误");
    } finally {
      setAdjusting(false);
    }
  }, [worldId, selectedCharId, sliderValues]);

  // ── Lock chapter ────────────────────────────────────────────────

  const handleToggleLock = useCallback(async (chapterId: string) => {
    if (!worldId) return;
    setLockResult("");
    try {
      const currentlyLocked = lockedChapters.has(chapterId);
      const res = await fetch(`/api/v1/worlds/${worldId}/chapters/${chapterId}/lock`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ locked: !currentlyLocked }),
      });
      if (res.ok) {
        // Toggle local locked state
        setLockedChapters(prev => {
          const next = new Set(prev);
          if (currentlyLocked) next.delete(chapterId);
          else next.add(chapterId);
          return next;
        });
        setLockResult(currentlyLocked ? "🔓 已解锁" : "🔒 已锁定");
      } else {
        setLockResult(`❌ 操作失败`);
      }
    } catch {
      setLockResult("❌ 网络错误");
    }
  }, [worldId, lockedChapters]);

  // ── Pause / Resume ──────────────────────────────────────────────

  const handleTogglePause = useCallback(async () => {
    if (!worldId) return;
    setPauseResult("");
    try {
      const res = await fetch(`/api/v1/worlds/${worldId}/tick/pause`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ paused: !isPaused }),
      });
      if (res.ok) {
        setIsPaused(!isPaused);
        setPauseResult(isPaused ? "✅ 已恢复推演" : "⏸ 已暂停推演");
      }
    } catch {
      setPauseResult("❌ 操作失败");
    }
  }, [worldId, isPaused]);

  // ── Render ──────────────────────────────────────────────────────

  if (!worldId) return null;

  const tabs = [
    { key: "inject",  label: "注入事件", icon: "📝" },
    { key: "adjust",  label: "调整角色", icon: "🎭" },
    { key: "lock",    label: "锁定章节", icon: "🔒" },
    { key: "pause",   label: "暂停控制", icon: "⏯" },
  ] as const;

  return (
    <>
      {/* Floating toggle button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 z-50 w-12 h-12 bg-purple-700 hover:bg-purple-600 text-white rounded-full shadow-xl flex items-center justify-center text-xl transition-all hover:scale-110"
        title="作者干预面板"
      >
        {isOpen ? "✕" : "⚡"}
      </button>

      {/* Panel */}
      {isOpen && (
        <div className="fixed bottom-20 right-6 z-50 w-96 max-h-[70vh] bg-gray-900 border border-gray-700 rounded-xl shadow-2xl overflow-hidden flex flex-col">
          {/* Header */}
          <div className="px-4 py-3 border-b border-gray-700 bg-gray-800/50">
            <h3 className="text-sm font-bold text-purple-300">⚡ 作者干预面板</h3>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-gray-700">
            {tabs.map(t => (
              <button
                key={t.key}
                onClick={() => setActiveTab(t.key)}
                className={`flex-1 py-2 text-xs font-medium transition-colors ${
                  activeTab === t.key
                    ? "text-purple-300 border-b-2 border-purple-500 bg-gray-800/30"
                    : "text-gray-500 hover:text-gray-300 hover:bg-gray-800/20"
                }`}
              >
                {t.icon} {t.label}
              </button>
            ))}
          </div>

          {/* Tab content */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3 text-sm">

            {/* ── Inject Tab ── */}
            {activeTab === "inject" && (
              <div className="space-y-3">
                <div>
                  <label className="text-gray-400 text-xs block mb-1">事件类型</label>
                  <div className="grid grid-cols-3 gap-1.5">
                    {INJECTABLE_EVENTS.map(ev => (
                      <button
                        key={ev.type}
                        onClick={() => setEventType(ev.type)}
                        className={`px-2 py-1.5 rounded text-xs transition-colors ${
                          eventType === ev.type
                            ? "bg-purple-700 text-white"
                            : "bg-gray-800 text-gray-400 hover:bg-gray-700"
                        }`}
                      >
                        {ev.icon} {ev.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="text-gray-400 text-xs block mb-1">事件描述</label>
                  <textarea
                    value={eventDesc}
                    onChange={e => setEventDesc(e.target.value)}
                    rows={3}
                    className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-xs text-gray-200 resize-none focus:outline-none focus:border-purple-600"
                    placeholder="描述要注入的事件..."
                  />
                </div>

                <div className="flex gap-2">
                  <div className="flex-1">
                    <label className="text-gray-400 text-xs block mb-1">重要性</label>
                    <div className="flex gap-1">
                      {[1,2,3,4,5].map(i => (
                        <button
                          key={i}
                          onClick={() => setEventImportance(i)}
                          className={`flex-1 py-1 rounded text-xs ${
                            eventImportance === i
                              ? "bg-yellow-700 text-yellow-200"
                              : "bg-gray-800 text-gray-500"
                          }`}
                        >★{i}</button>
                      ))}
                    </div>
                  </div>
                  <div className="flex-1">
                    <label className="text-gray-400 text-xs block mb-1">目标角色（可选）</label>
                    <select
                      value={eventTarget}
                      onChange={e => setEventTarget(e.target.value)}
                      className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-xs text-gray-200"
                    >
                      <option value="">无特定目标</option>
                      {(characters || []).map((c: any) => (
                        <option key={c.id} value={c.name}>{c.name}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <button
                  onClick={handleInject}
                  disabled={injecting || !eventDesc.trim()}
                  className="w-full py-2 bg-purple-700 hover:bg-purple-600 disabled:bg-gray-700 disabled:text-gray-500 rounded text-xs font-medium transition-colors"
                >
                  {injecting ? "注入中..." : "📝 注入事件"}
                </button>

                {injectResult && (
                  <div className="text-xs text-center">{injectResult}</div>
                )}
              </div>
            )}

            {/* ── Adjust Tab ── */}
            {activeTab === "adjust" && (
              <div className="space-y-3">
                <div>
                  <label className="text-gray-400 text-xs block mb-1">选择角色</label>
                  <select
                    value={selectedCharId}
                    onChange={e => handleSelectChar(e.target.value)}
                    className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-xs text-gray-200"
                  >
                    <option value="">选择角色...</option>
                    {(characters || []).map((c: any) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>

                {selectedCharId && (
                  <>
                    {/* Entry tick slider */}
                    <div>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-gray-400">出场时机 (Tick)</span>
                        <span className="text-purple-300 font-mono">{sliderValues.entry_tick ?? 0}</span>
                      </div>
                      <input
                        type="range" min="0" max="100" step="1"
                        value={sliderValues.entry_tick ?? 0}
                        onChange={e => handleSliderChange("entry_tick", parseInt(e.target.value))}
                        className="w-full h-1.5 bg-gray-700 rounded-full appearance-none cursor-pointer accent-purple-600"
                      />
                      <div className="flex justify-between text-[10px] text-gray-600 mt-0.5">
                        <span>0 = 立即出场</span>
                        <span>100 = 后期出场</span>
                      </div>
                    </div>
                    {TRAITS.map(t => (
                      <div key={t.key}>
                        <div className="flex justify-between text-xs mb-1">
                          <span className="text-gray-400">{t.label}</span>
                          <span className="text-purple-300 font-mono">{sliderValues[t.key].toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.01"
                          value={sliderValues[t.key]}
                          onChange={e => handleSliderChange(t.key, parseFloat(e.target.value))}
                          className="w-full h-1.5 bg-gray-700 rounded-full appearance-none cursor-pointer accent-purple-600"
                        />
                      </div>
                    ))}

                    <button
                      onClick={handleAdjust}
                      disabled={adjusting}
                      className="w-full py-2 bg-purple-700 hover:bg-purple-600 disabled:bg-gray-700 rounded text-xs font-medium transition-colors"
                    >
                      {adjusting ? "保存中..." : "💾 保存修改"}
                    </button>

                    {adjustResult && (
                      <div className="text-xs text-center">{adjustResult}</div>
                    )}
                  </>
                )}
              </div>
            )}

            {/* ── Lock Tab ── */}
            {activeTab === "lock" && (
              <div className="space-y-2">
                {chapters.length === 0 ? (
                  <div className="text-gray-500 text-xs text-center py-4">暂无章节</div>
                ) : (
                  chapters.map((ch: any) => (
                    <div
                      key={ch.id}
                      className="flex items-center justify-between bg-gray-800 rounded-lg px-3 py-2"
                    >
                      <div className="flex-1 min-w-0">
                        <div className="text-xs text-gray-300 truncate">
                          Ch.{ch.index} {(ch.title || "").replace("[锁定]", "")}
                        </div>
                        <div className="text-[10px] text-gray-500">
                          T{ch.start_tick}–{ch.end_tick}
                        </div>
                      </div>
                      <button
                        onClick={() => handleToggleLock(ch.id)}
                        className={`px-2 py-1 rounded text-[10px] transition-colors ${
                          lockedChapters.has(ch.id)
                            ? "bg-yellow-700/50 text-yellow-300 hover:bg-yellow-700"
                            : "bg-gray-700 text-gray-400 hover:bg-gray-600"
                        }`}
                      >
                        {lockedChapters.has(ch.id) ? "🔒 已锁定" : "🔓 锁定"}
                      </button>
                    </div>
                  ))
                )}

                {lockResult && (
                  <div className="text-xs text-center">{lockResult}</div>
                )}
              </div>
            )}

            {/* ── Pause Tab ── */}
            {activeTab === "pause" && (
              <div className="space-y-3 text-center py-4">
                <div className={`text-4xl mb-2 ${isPaused ? "text-yellow-400" : "text-green-400"}`}>
                  {isPaused ? "⏸" : "▶"}
                </div>
                <div className="text-gray-300 text-sm font-medium">
                  {isPaused ? "推演已暂停" : "推演进行中"}
                </div>
                <div className="text-gray-500 text-xs">
                  {isPaused
                    ? "点击恢复按钮继续故事推演"
                    : "点击暂停按钮暂停故事推演"
                  }
                </div>
                <button
                  onClick={handleTogglePause}
                  className={`w-full py-3 rounded-lg text-sm font-bold transition-colors ${
                    isPaused
                      ? "bg-green-700 hover:bg-green-600 text-white"
                      : "bg-yellow-700 hover:bg-yellow-600 text-white"
                  }`}
                >
                  {isPaused ? "▶ 恢复推演" : "⏸ 暂停推演"}
                </button>

                {pauseResult && (
                  <div className="text-xs">{pauseResult}</div>
                )}
              </div>
            )}

          </div>

          {/* Footer */}
          <div className="px-4 py-2 border-t border-gray-700 bg-gray-800/30 text-[10px] text-gray-600 text-center">
            后端 API 全部就绪 • Phase 2
          </div>
        </div>
      )}
    </>
  );
}
