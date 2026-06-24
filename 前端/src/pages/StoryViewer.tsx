/** StoryViewer – view narrative events and chapters. */

import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useGameStore } from "../store/gameStore";
import EventLog from "../components/EventLog";
import TickControl from "../components/TickControl";
import Timeline from "../components/Timeline/Timeline";
import InterventionPanel from "../components/InterventionPanel/InterventionPanel";
import { useI18n } from "../i18n";

export default function StoryViewer() {
  const { t, lang } = useI18n();
  const { id } = useParams<{ id: string }>();
  const { chapters, loadChapters, loadWorld } = useGameStore();
  const [showTimeline] = useState(true);

  useEffect(() => {
    if (id) {
      loadWorld(id);
      loadChapters(id);
    }
  }, [id, loadWorld, loadChapters]);

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <h1 className="text-xl font-bold text-white">{t("nav.story")}</h1>

      <TickControl />

      {/* Timeline */}
      {showTimeline && <Timeline worldId={id} />}

      {/* Intervention Panel */}
      <InterventionPanel worldId={id} />

      {/* Chapters */}
      {chapters.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
            {t("narrative.chapters")}
          </h2>
          {chapters.map((ch) => (
            <details
              key={ch.id}
              className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden"
            >
              <summary className="px-4 py-2 cursor-pointer hover:bg-gray-800 transition-colors flex items-center gap-3">
                <span className="text-cyan-400 font-medium">
                  {t("narrative.chapters")}.{ch.index}
                </span>
                <span className="text-gray-200">{ch.title || `${t("narrative.chapters")} ${ch.index}`}</span>
                <span className="text-xs text-gray-600 ml-auto">
                  {t("narrative.tick")}s {ch.start_tick}–{ch.end_tick} &middot; {ch.word_count} {lang === "zh-CN" ? "字" : "words"}
                </span>
                <a
                  href={`/api/v1/worlds/${id}/chapters/${ch.id}/download`}
                  download={`${ch.title || 'chapter'}.txt`}
                  onClick={(e) => e.stopPropagation()}
                  className="text-xs text-purple-400 hover:text-purple-300 ml-2"
                >
                  ⬇ TXT
                </a>
              </summary>
              <div className="px-4 py-3 border-t border-gray-800">
                {ch.summary && (
                  <p className="text-sm text-gray-400 mb-2 italic">{ch.summary}</p>
                )}
                {ch.content ? (
                  <div className="text-sm text-gray-300 whitespace-pre-wrap leading-relaxed">
                    {ch.content}
                  </div>
                ) : (
                  <p className="text-xs text-gray-600">{t("narrative.noChapters")}</p>
                )}
              </div>
            </details>
          ))}
        </div>
      )}

      {/* Event stream */}
      <div className="space-y-2">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
          {t("narrative.events")}
        </h2>
        <EventLog worldId={id} />
      </div>
    </div>
  );
}
