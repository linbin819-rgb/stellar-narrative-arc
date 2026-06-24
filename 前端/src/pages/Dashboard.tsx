/** Dashboard – worlds list and quick actions. */

/** Dashboard – worlds list and quick actions. */

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useGameStore } from "../store/gameStore";
import { api } from "../api/client";
import { useI18n } from "../i18n";

export default function Dashboard() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const worlds = useGameStore((s) => s.worlds);
  const loadWorlds = useGameStore((s) => s.loadWorlds);
  const createWorld = useGameStore((s) => s.createWorld);
  const [newWorldName, setNewWorldName] = useState("");
  const [newWorldDesc, setNewWorldDesc] = useState("");
  const [newWorldGenre, setNewWorldGenre] = useState("");
  const [newWorldConflict, setNewWorldConflict] = useState("");
  const [newWorldScene, setNewWorldScene] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState("");

  useEffect(() => {
    loadWorlds();
  }, [loadWorlds]);

  const handleCreate = async () => {
    if (!newWorldName.trim()) return;
    const world = await createWorld(newWorldName.trim(), newWorldDesc.trim(), newWorldGenre, newWorldConflict, newWorldScene);
    setNewWorldName("");
    setNewWorldDesc("");
    setNewWorldGenre("");
    setNewWorldConflict("");
    setNewWorldScene("");
    navigate(`/world/${world.id}`);
  };

  const handleDelete = async (e: React.MouseEvent, worldId: string, worldName: string) => {
    e.stopPropagation();
    if (deletingId === worldId) {
      setDeletingId(null);
    } else {
      setDeletingId(worldId);
    }
  };

  const confirmDelete = async (e: React.MouseEvent, worldId: string) => {
    e.stopPropagation();
    setDeleteError("");
    try {
      console.log('[Dashboard] Deleting world:', worldId);
      await api.deleteWorld(worldId);
      console.log('[Dashboard] Delete OK');
      await loadWorlds();
      setDeletingId(null);
    } catch (err: any) {
      console.error('[Dashboard] Delete failed:', err);
      setDeleteError(err.message || String(err));
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-white">{t("dashboard.title")}</h1>

      {/* Create World */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-3">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
          {t("dashboard.createWorld")}
        </h2>
        <input
          type="text"
          placeholder={t("world.namePlaceholder")}
          value={newWorldName}
          onChange={(e) => setNewWorldName(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
        />
        <textarea
          placeholder={t("world.descPlaceholder")}
          value={newWorldDesc}
          onChange={(e) => setNewWorldDesc(e.target.value)}
          rows={2}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600 resize-none"
        />
        <select
          value={newWorldGenre}
          onChange={(e) => setNewWorldGenre(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
        >
          <option value="">{t("world.genrePlaceholder")}</option>
          <option value="fantasy">{t("genre.fantasy")}</option>
          <option value="sci_fi">{t("genre.sci_fi")}</option>
          <option value="xianxia">{t("genre.xianxia")}</option>
          <option value="wuxia">{t("genre.wuxia")}</option>
          <option value="urban">{t("genre.urban")}</option>
          <option value="historical">{t("genre.historical")}</option>
          <option value="apocalyptic">{t("genre.apocalyptic")}</option>
          <option value="horror">{t("genre.horror")}</option>
          <option value="mystery">{t("genre.mystery")}</option>
          <option value="romance">{t("genre.romance")}</option>
          <option value="custom">{t("genre.custom")}</option>
        </select>
        <input
          type="text"
          placeholder={t("world.conflictPlaceholder")}
          value={newWorldConflict}
          onChange={(e) => setNewWorldConflict(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
        />
        <textarea
          placeholder={t("world.scenePlaceholder")}
          value={newWorldScene}
          onChange={(e) => setNewWorldScene(e.target.value)}
          rows={2}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600 resize-none"
        />
        <button
          onClick={handleCreate}
          disabled={!newWorldName.trim()}
          className="px-4 py-2 bg-cyan-700 hover:bg-cyan-600 disabled:bg-gray-700 disabled:text-gray-500 rounded-md text-sm font-medium transition-colors"
        >
          {t("world.createBtn")}
        </button>
      </div>

                {deleteError && (
                  <div className="bg-red-900/30 border border-red-800 text-red-300 text-xs rounded px-3 py-2 mb-4">
                    {t('common.error')}: {deleteError}
                  </div>
                )}
                {/* Worlds List */}
      <div className="space-y-2">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
          {t("world.yourWorlds")}
        </h2>
        {worlds.length === 0 ? (
          <p className="text-gray-600 text-sm">{t("world.noWorlds")}</p>
        ) : (
          <div className="grid gap-3">
            {worlds.map((world) => (
              <div
                key={world.id}
                className="bg-gray-900 border border-gray-800 rounded-lg p-4 flex items-center justify-between hover:border-gray-700 transition-colors cursor-pointer"
                onClick={() => navigate(`/world/${world.id}`)}
              >
                <div>
                  <h3 className="text-base font-medium text-gray-200">{world.name}</h3>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {world.description || t("world.noDesc")} &middot; {world.status}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/world/${world.id}/characters`);
                    }}
                    className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 rounded"
                  >
                    {t("dashboard.charactersBtn")}
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/world/${world.id}/story`);
                    }}
                    className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 rounded"
                  >
                    {t("dashboard.storyBtn")}
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/world/${world.id}/starmap`);
                    }}
                    className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 rounded"
                  >
                    {t("dashboard.starmapBtn")}
                  </button>
                  <button
                    onClick={(e) => handleDelete(e, world.id, world.name)}
                    className="px-2 py-1 text-xs bg-red-900/30 hover:bg-red-800 text-red-400 hover:text-red-300 rounded transition-colors"
                  >
                    {deletingId === world.id ? t("common.cancel") : t("common.delete")}
                  </button>
                </div>
                {deletingId === world.id && (
                  <div className="mt-2 flex items-center gap-2 text-xs" onClick={(e) => e.stopPropagation()}>
                    <span className="text-red-400">{t("world.confirmDelete").replace('{name}', world.name)}</span>
                    <button onClick={(e) => confirmDelete(e, world.id)} className="px-2 py-0.5 bg-red-700 hover:bg-red-600 rounded text-white">{t("common.confirm")}</button>
                    <button onClick={() => setDeletingId(null)} className="px-2 py-0.5 bg-gray-700 hover:bg-gray-600 rounded">{t("common.cancel")}</button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
