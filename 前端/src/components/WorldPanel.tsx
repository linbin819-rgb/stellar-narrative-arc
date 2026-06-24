/** WorldPanel – displays world settings and metadata. */

import { useGameStore } from "../store/gameStore";
import { useI18n } from "../i18n";

export default function WorldPanel() {
  const { t } = useI18n();
  const world = useGameStore((s) => s.currentWorld);

  if (!world) {
    return (
      <div className="text-gray-500 text-sm p-4 border border-dashed border-gray-700 rounded-lg">
        {t("narrative.noWorldMsg")}
      </div>
    );
  }

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-cyan-400">{world.name}</h2>
        <span
          className={`text-xs px-2 py-0.5 rounded-full ${
            world.status === "active"
              ? "bg-green-900/40 text-green-400"
              : world.status === "paused"
              ? "bg-yellow-900/40 text-yellow-400"
              : "bg-gray-700 text-gray-400"
          }`}
        >
          {world.status === "active" ? t("world.status.active") : world.status === "paused" ? t("world.status.paused") : t("world.status.completed")}
        </span>
      </div>
      <p className="text-sm text-gray-400">
        {world.description || t("world.noDesc")}
      </p>
      {world.genre && (
        <p className="text-xs text-cyan-400">{t(`genre.${world.genre}`)}</p>
      )}
      {world.central_conflict && (
        <p className="text-xs text-yellow-400/70 italic">{world.central_conflict}</p>
      )}
      <div className="grid grid-cols-2 gap-3 text-xs text-gray-500">
        <div>
          <span className="text-gray-600">{t("world.rules")}:</span>{" "}
          {t("world.rulesDefined", { count: String(Object.keys(world.rules).length || 0) })}
        </div>
        <div>
          <span className="text-gray-600">{t("world.factions")}:</span>{" "}
          {t("world.factionsDefined", { count: String(world.factions.length) })}
        </div>
      </div>
    </div>
  );
}
