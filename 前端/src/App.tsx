import { Routes, Route, NavLink, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import WorldBuilder from "./pages/WorldBuilder";
import SettingsPage from "./components/SettingsPage";
import LanguageSwitcher from "./components/LanguageSwitcher";
import ReNovelPanel from "./components/ReNovelPanel";
import { useI18n } from "./i18n";
import { useGameStore } from "./store/gameStore";
import { api } from "./api/client";

function WorldList() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const worlds = useGameStore((s) => s.worlds);
  const loadWorlds = useGameStore((s) => s.loadWorlds);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [error, setError] = useState("");

  useEffect(() => { loadWorlds(); }, [loadWorlds]);

  const handleCreate = async () => {
    if (!name.trim()) return;
    setError("");
    try {
      const world = await api.createWorld({ name: name.trim(), description: desc.trim() });
      setName(""); setDesc("");
      await loadWorlds();
      navigate(`/world/${world.id}`);
    } catch (e: any) { setError(e.message); }
  };

  const confirmDelete = async (worldId: string) => {
    try {
      await api.deleteWorld(worldId);
      await loadWorlds();
      setDeletingId(null);
    } catch (e: any) { setError(e.message); }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      {error && <div className="bg-red-900/30 border border-red-800 text-red-300 text-xs rounded px-3 py-2">{error}</div>}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-3">
        <input type="text" placeholder={t("world.namePlaceholder")} value={name} onChange={(e) => setName(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600" />
        <textarea placeholder={t("world.descPlaceholder")} value={desc} onChange={(e) => setDesc(e.target.value)} rows={2}
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600 resize-none" />
        <button onClick={handleCreate} disabled={!name.trim()}
          className="px-4 py-2 bg-cyan-700 hover:bg-cyan-600 disabled:bg-gray-700 disabled:text-gray-500 rounded-md text-sm font-medium">
          {t("world.createBtn")}
        </button>
      </div>
      {worlds.length > 0 && (
        <div className="space-y-2">
          {worlds.map((w) => (
            <div key={w.id} className="bg-gray-900 border border-gray-800 rounded-lg p-3 flex items-center justify-between hover:border-gray-700 cursor-pointer"
              onClick={() => navigate(`/world/${w.id}`)}>
              <div>
                <h3 className="text-sm font-medium text-gray-200">{w.name}</h3>
                <p className="text-xs text-gray-500">{w.description || t("world.noDesc")}</p>
              </div>
              <div className="flex gap-1">
                {deletingId === w.id ? (
                  <>
                    <button onClick={(e) => { e.stopPropagation(); confirmDelete(w.id); }} className="px-2 py-1 text-xs bg-red-700 hover:bg-red-600 rounded text-white">{t("common.confirm")}</button>
                    <button onClick={(e) => { e.stopPropagation(); setDeletingId(null); }} className="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded">{t("common.cancel")}</button>
                  </>
                ) : (
                  <button onClick={(e) => { e.stopPropagation(); setDeletingId(w.id); }} className="px-2 py-1 text-xs bg-red-900/30 hover:bg-red-800 text-red-400 rounded">{t("common.delete")}</button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function App() {
  const { t } = useI18n();
  const worlds = useGameStore((s) => s.worlds);
  const loadWorlds = useGameStore((s) => s.loadWorlds);

  useEffect(() => { loadWorlds(); }, [loadWorlds]);

  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <aside className="w-60 bg-gray-900 border-r border-gray-800 flex flex-col">
        <div className="p-4 border-b border-gray-800">
          <h1 className="text-lg font-bold text-cyan-400">{t("app.title")}</h1>
          <p className="text-xs text-gray-500 mt-1">{t("app.subtitle")}</p>
        </div>
        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          <NavLink
            to="/"
            className={({ isActive }) =>
              `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors mb-2 ${
                isActive ? "bg-cyan-900/30 text-cyan-300" : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
              }`
            }
          >
            <span>➕</span>
            <span>{t("world.create")}</span>
          </NavLink>
          {worlds.length === 0 ? (
            <p className="text-xs text-gray-600 px-3 py-2">{t("world.noWorlds")}</p>
          ) : (
            worlds.map((w) => (
              <NavLink
                key={w.id}
                to={`/world/${w.id}`}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors ${
                    isActive
                      ? "bg-cyan-900/30 text-cyan-300"
                      : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
                  }`
                }
              >
                <span>🌍</span>
                <span>{w.name}</span>
              </NavLink>
            ))
          )}
          <div className="mt-4 pt-4 border-t border-gray-800">
            <NavLink
              to="/renovel"
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors mb-1 ${
                  isActive ? "bg-purple-900/30 text-purple-300" : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
                }`
              }
            >
              <span>🔍</span>
              <span>ReNovel 精修</span>
            </NavLink>
            <NavLink
              to="/settings"
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive ? "bg-cyan-900/30 text-cyan-300" : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
                }`
              }
            >
              <span>⚙️</span>
              <span>{t("nav.settings")}</span>
            </NavLink>
          </div>
        </nav>
        <div className="p-3 border-t border-gray-800 flex items-center justify-between">
          <span className="text-xs text-gray-600">v0.1.0</span>
          <LanguageSwitcher />
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto p-6">
        <Routes>
          <Route path="/" element={<WorldList />} />
          <Route path="/world/:id" element={<WorldBuilder />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/renovel" element={<ReNovelPanel />} />
          <Route path="*" element={
            <div className="flex items-center justify-center h-full text-gray-500">
              <div className="text-center">
                <h2 className="text-2xl font-bold mb-2">{t("404.title")}</h2>
                <p>{t("404.message")}</p>
              </div>
            </div>
          } />
        </Routes>
      </main>
    </div>
  );
}
