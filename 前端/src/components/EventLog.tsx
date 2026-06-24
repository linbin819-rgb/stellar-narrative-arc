/** EventLog – chapter-grouped event list with inline editing. */

import { useEffect, useRef, useState } from "react";
import { useGameStore } from "../store/gameStore";
import { useI18n } from "../i18n";

const EVENT_TYPE_STYLES: Record<string, { color: string; icon: string }> = {
  battle:  { color: "border-l-red-500",   icon: "⚔" },
  conflict:{ color: "border-l-red-500",   icon: "⚔" },
  victory: { color: "border-l-amber-500", icon: "🏆" },
  loss:    { color: "border-l-red-700",   icon: "💔" },
  betrayal:{ color: "border-l-purple-500", icon: "🗡" },
  dialogue:{ color: "border-l-green-500",  icon: "💬" },
  action:  { color: "border-l-blue-500",   icon: "▶" },
  discovery:{ color: "border-l-cyan-500",  icon: "💡" },
  plot_advance:{ color: "border-l-yellow-500", icon: "📖" },
};

function getEventStyle(type: string): { color: string; icon: string } {
  return EVENT_TYPE_STYLES[type] ?? { color: "border-l-gray-600", icon: "•" };
}

const IMPORTANCE_COLORS: Record<number, string> = {
  1: "border-l-gray-700",
  2: "border-l-gray-500",
  3: "border-l-yellow-700",
  4: "border-l-orange-700",
  5: "border-l-red-700",
};

interface EditingEvent {
  id: string;
  summary: string;
  content: string;
  event_type: string;
  importance: number;
}

export default function EventLog({ worldId }: { worldId: string | undefined }) {
  const { t } = useI18n();
  const { events, chapters, loadChapters, loadEvents } = useGameStore();
  const [editing, setEditing] = useState<EditingEvent | null>(null);
  const [savingEvent, setSavingEvent] = useState(false);
  const [selectedChapter, setSelectedChapter] = useState<string>("all");
  const bottomRef = useRef<HTMLDivElement>(null);

  // Poll for fresh events and chapters every 3 seconds
  useEffect(() => {
    if (!worldId) return;
    const fetchAll = async () => {
      await loadEvents(worldId);
      await loadChapters(worldId);
    };
    fetchAll();
    const timer = setInterval(fetchAll, 3000);
    // Listen for timeline jumps
    const handleJump = (e: CustomEvent) => {
      const tick = e.detail?.tick;
      if (tick) {
        const el = document.querySelector(`[data-tick="${tick}"]`);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    };
    window.addEventListener("timeline-jump", handleJump as EventListener);
    return () => {
      clearInterval(timer);
      window.removeEventListener("timeline-jump", handleJump as EventListener);
    };
  }, [worldId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events.length]);

  if (!worldId) return null;

  // Group events by chapter: for each event, find the matching chapter by tick range
  const chaptersArr = chapters || [];
  const eventsArr = events || [];
  const sortedChapters = [...chaptersArr].sort((a, b) => a.index - b.index);
  // Warn about overlapping chapter ranges
  if (sortedChapters.length > 1) {
    for (let i = 0; i < sortedChapters.length - 1; i++) {
      const cur = sortedChapters[i];
      const nxt = sortedChapters[i + 1];
      if (cur.end_tick >= nxt.start_tick) {
        console.warn(
          `[EventLog] Chapter ${cur.index}(T${cur.start_tick}-${cur.end_tick}) ` +
          `overlaps Chapter ${nxt.index}(T${nxt.start_tick}-${nxt.end_tick})`
        );
      }
    }
  }
  const getChapterLabel = (tick: number) => {
    const labelPre = "\u5e8f\u7ae0";  // 序章 (unicode escape)
    if (sortedChapters.length > 0 && tick < sortedChapters[0].start_tick) {
      return labelPre;
    }
    for (const ch of sortedChapters) {
      if (tick >= ch.start_tick && tick <= ch.end_tick) {
        return `${t("narrative.chapters")} ${ch.index}: ${ch.title || ""}`;
      }
    }
    return undefined;
  };

  // Filter events by selected chapter
  const filteredEvents = selectedChapter === "all"
    ? eventsArr
    : eventsArr.filter((ev: any) => {
        const ch = sortedChapters.find(c => c.index === parseInt(selectedChapter));
        return ch && ev.tick >= ch.start_tick && ev.tick <= ch.end_tick;
      });

  let lastChapter: string | undefined = undefined;
  const groupedEvents: { chapter?: string; events: any[] }[] = [];
  for (const ev of filteredEvents) {
    const chLabel = getChapterLabel(ev.tick);
    if (chLabel !== lastChapter || groupedEvents.length === 0) {
      lastChapter = chLabel;
      groupedEvents.push({ chapter: chLabel, events: [ev] });
    } else {
      groupedEvents[groupedEvents.length - 1].events.push(ev);
    }
  }

  const handleSaveEdit = async () => {
    if (!editing || !worldId) return;
    setSavingEvent(true);
    try {
      const res = await fetch(`/api/v1/worlds/${worldId}/events/${editing.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          summary: editing.summary,
          content: editing.content,
          event_type: editing.event_type,
          importance: editing.importance,
        }),
      });
      if (res.ok) {
        loadEvents(worldId);
        loadChapters(worldId);
      }
    } catch (e) {
      console.error("Failed to save event:", e);
    } finally {
      setSavingEvent(false);
      setEditing(null);
    }
  };

  if (eventsArr.length === 0) {
    return (
      <div className="text-gray-600 text-sm p-4 border border-dashed border-gray-800 rounded-lg text-center">
        {t("narrative.noEvents")}
      </div>
    );
  }

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
      <div className="px-4 py-2 border-b border-gray-800 text-xs text-gray-500 uppercase tracking-wider flex items-center gap-3">
        <span>{t("narrative.events")} ({filteredEvents.length})</span>
        <select
          value={selectedChapter}
          onChange={(e) => setSelectedChapter(e.target.value)}
          className="bg-gray-800 border border-gray-700 rounded px-2 py-0.5 text-xs text-gray-300 focus:outline-none focus:border-purple-600"
        >
          <option value="all">{t("narrative.allChapters")}</option>
          {sortedChapters.map((ch: any) => {
            const label = ch.title
              ? `${t("narrative.chapters")} ${ch.index}: ${ch.title}`
              : `${t("narrative.chapters")} ${ch.index}`;
            return (
              <option key={ch.id} value={String(ch.index)}>{label}</option>
            );
          })}
        </select>
      </div>
      <div className="max-h-[60vh] overflow-y-auto p-2 space-y-3">
        {groupedEvents.map((group, gi) => (
          <div key={gi}>
            {group.chapter && (
              <div className="text-xs font-bold text-purple-400 bg-purple-900/20 px-3 py-1.5 rounded mb-1 border-l-2 border-purple-600">
                {group.chapter}
              </div>
            )}
            <div className="space-y-1">
              {group.events.map((ev: any) => {
                const isEditing = editing !== null && editing.id === ev.id;
                return (
                  <div
                    key={ev.id}
                    data-tick={ev.tick}
                    className={`border-l-2 pl-3 py-1.5 text-sm ${
                      IMPORTANCE_COLORS[ev.importance] ?? "border-l-gray-700"
                    } hover:bg-gray-800/50 rounded-r transition-colors group`}
                  >
                    {isEditing && editing !== null ? (() => {
                      const ed = editing;
                      return (
                      /* Inline Edit Form */
                      <div className="space-y-2 py-1">
                        <div className="flex items-center gap-2">
                          <span className="text-gray-600 text-xs">[T{ev.tick}]</span>
                          <select
                            value={ed.event_type}
                            onChange={(e) => setEditing({ id: ed.id, summary: ed.summary, content: ed.content, event_type: e.target.value, importance: ed.importance })}
                            className="bg-gray-700 text-gray-200 text-xs rounded px-1 py-0.5"
                          >
                            {["dialogue","action","inner_thought","move","conflict","discovery","cooperate","betray","victory","loss","scheme","flee"].map(t => (
                              <option key={t} value={t}>{t}</option>
                            ))}
                          </select>
                          <select
                            value={ed.importance}
                            onChange={(e) => setEditing({ id: ed.id, summary: ed.summary, content: ed.content, event_type: ed.event_type, importance: parseInt(e.target.value) })}
                            className="bg-gray-700 text-gray-200 text-xs rounded px-1 py-0.5"
                          >
                            {[1,2,3,4,5].map(i => (
                              <option key={i} value={i}>★{i}</option>
                            ))}
                          </select>
                        </div>
                        <textarea
                          value={ed.content || ed.summary}
                          onChange={(e) => setEditing({ id: ed.id, summary: ed.summary, content: e.target.value, event_type: ed.event_type, importance: ed.importance })}
                          rows={4}
                          className="w-full bg-gray-700 border border-gray-600 rounded px-2 py-1 text-sm text-gray-200 resize-y"
                        />
                        <div className="flex gap-2">
                          <button
                            onClick={handleSaveEdit}
                            disabled={savingEvent}
                            className="px-2 py-0.5 bg-purple-700 hover:bg-purple-600 rounded text-xs"
                          >
                            {savingEvent ? "..." : t("common.save")}
                          </button>
                          <button
                            onClick={() => setEditing(null)}
                            className="px-2 py-0.5 bg-gray-700 hover:bg-gray-600 rounded text-xs"
                          >
                            {t("common.cancel")}
                          </button>
                        </div>
                      </div>
                      );
                    })() : (
                      /* Display Mode */
                      <div>
                        <div className="flex items-center gap-1 mb-0.5">
                          <span className="text-gray-600 text-xs">[T{ev.tick}]</span>
                          <span className="text-xs" title={ev.event_type}>{getEventStyle(ev.event_type).icon}</span>
                          <span className="text-gray-500 text-xs uppercase">{ev.event_type}</span>
                          <span className="text-yellow-500 text-xs ml-auto opacity-0 group-hover:opacity-100 transition-opacity">
                            {"★".repeat(ev.importance)}
                          </span>
                        </div>
                        <div className="flex items-start gap-2">
                          <span className="flex-1 text-gray-300 whitespace-pre-wrap">{ev.content || ev.summary}</span>
                          <button
                            onClick={() => setEditing({
                              id: ev.id,
                              summary: ev.summary || "",
                              content: ev.content || "",
                              event_type: ev.event_type || "action",
                              importance: ev.importance || 1,
                            })}
                            className="opacity-0 group-hover:opacity-100 transition-opacity text-gray-500 hover:text-cyan-400 text-xs px-1"
                            title={t("common.edit")}
                          >
                            ✎
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
