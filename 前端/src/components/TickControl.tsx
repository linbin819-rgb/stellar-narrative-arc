/** TickControl – chapter generation trigger with timeout and error handling. */

import { useState } from "react";
import { useGameStore } from "../store/gameStore";
import { api } from "../api/client";

export default function TickControl() {
  const { currentWorld, loadChapters, loadEvents } = useGameStore();
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const handleGenerate = async () => {
    if (!currentWorld || generating) return;
    setGenerating(true);
    setError("");

    // Abort after 60s to prevent infinite hang
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 60000);

    try {
      const data = await api.generateChapter(
        currentWorld.id,
        { batch_size: 0 }, // 0 = from existing events
        controller.signal,
      );
      clearTimeout(timeout);

      if (data && !data.chapter_id) {
        setError("世界已暂停或无事件生成");
      }
      await loadChapters(currentWorld.id);
      await loadEvents(currentWorld.id);
    } catch (err: unknown) {
      clearTimeout(timeout);
      if (err instanceof DOMException && err.name === "AbortError") {
        setError("生成超时（>60s），请重试");
      } else {
        setError(err instanceof Error ? err.message : "生成失败");
      }
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-3 flex items-center gap-3">
      <button
        onClick={handleGenerate}
        disabled={!currentWorld || generating}
        className="px-4 py-2 bg-purple-700 hover:bg-purple-600 disabled:bg-gray-700 disabled:text-gray-600 rounded-md text-sm font-medium transition-colors"
      >
        {generating ? "⏳ 生成中..." : "📖 生成章节"}
      </button>

      {generating && (
        <span className="text-xs text-yellow-400">正在生成（约30秒）...</span>
      )}

      {error && (
        <span className="text-xs text-red-400">{error}</span>
      )}

      <div className="flex-1" />

      {currentWorld && (
        <span className="text-xs text-gray-500">
          LLM 生成需约30秒
        </span>
      )}
    </div>
  );
}
