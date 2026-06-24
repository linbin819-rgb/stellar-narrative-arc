/** WorldBuilder – view and edit world settings with inline tab switching. */

import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useGameStore } from "../store/gameStore";
import WorldPanel from "../components/WorldPanel";
import TickControl from "../components/TickControl";
import EventLog from "../components/EventLog";
import CharacterCreator from "./CharacterCreator";
import StoryViewer from "./StoryViewer";
import StarMap from "./StarMap";
import { useWebSocket } from "../hooks/useWebSocket";
import { useI18n } from "../i18n";

type TabKey = "overview" | "characters" | "story" | "starmap";

function CreateWorldForm() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const createWorld = useGameStore((s) => s.createWorld);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [genre, setGenre] = useState("");
  const [conflict, setConflict] = useState("");
  const [scene, setScene] = useState("");

  const handleCreate = async () => {
    if (!name.trim()) return;
    const world = await createWorld(name, desc, genre, conflict, scene);
    navigate(`/world/${world.id}`);
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 space-y-4">
      <input
        type="text"
        placeholder={t("world.namePlaceholder")}
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
        autoFocus
      />
      <textarea
        placeholder={t("world.descPlaceholder")}
        value={desc}
        onChange={(e) => setDesc(e.target.value)}
        rows={3}
        className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600 resize-none"
      />
      <select
        value={genre}
        onChange={(e) => setGenre(e.target.value)}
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
        value={conflict}
        onChange={(e) => setConflict(e.target.value)}
        className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
      />
      <textarea
        placeholder={t("world.scenePlaceholder")}
        value={scene}
        onChange={(e) => setScene(e.target.value)}
        rows={2}
        className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-cyan-600 resize-none"
      />
      <button
        onClick={handleCreate}
        disabled={!name.trim()}
        className="px-4 py-2 bg-cyan-700 hover:bg-cyan-600 disabled:bg-gray-700 rounded-md text-sm font-medium"
      >
        {t("world.createBtn")}
      </button>
    </div>
  );
}

const TABS: { key: TabKey; label: string }[] = [
  { key: "overview", label: "📋 总览" },
  { key: "characters", label: "👤 角色管理" },
  { key: "story", label: "📖 故事查看" },
  { key: "starmap", label: "✨ 关系星图" },
];

export default function WorldBuilder() {
  const { t } = useI18n();
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { loadWorld, loadCharacters, loadEvents, loadChapters, currentWorld } = useGameStore();
  const [activeTab, setActiveTab] = useState<TabKey>("overview");

  useWebSocket(id ?? null);

  useEffect(() => {
    if (!id || id === "undefined") {
      useGameStore.setState({ currentWorld: null, characters: [], events: [], chapters: [] });
      return;
    }
    const state = useGameStore.getState();
    if (!state.currentWorld || state.currentWorld.id !== id) {
      loadWorld(id);
      loadCharacters(id);
      loadEvents(id);
      loadChapters(id);
    }
  }, [id, loadWorld, loadCharacters, loadEvents, loadChapters]);

  if (!currentWorld) {
    return (
      <div className="flex items-center justify-center h-full text-gray-500">
        {t("common.loading")}
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-4">
      {/* Tab navigation bar */}
      <nav className="flex gap-1 border-b border-gray-800 pb-2">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-3 py-1.5 text-sm rounded-t-md transition-colors ${
              activeTab === tab.key
                ? "bg-gray-800 text-cyan-400 border-b-2 border-cyan-600"
                : "text-gray-500 hover:text-gray-300"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {/* Tab content — CSS hide/show instead of mount/unmount to preserve component state */}
      <div className={activeTab === "overview" ? "" : "hidden"}>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-1 space-y-4">
            <WorldPanel />
            <TickControl />
          </div>
          <div className="lg:col-span-2">
            <EventLog worldId={id} />
          </div>
        </div>
      </div>

      <div className={activeTab === "characters" ? "" : "hidden"}>
        <CharacterCreator />
      </div>

      <div className={activeTab === "story" ? "" : "hidden"}>
        <StoryViewer />
      </div>

      <div className={activeTab === "starmap" ? "" : "hidden"}>
        <StarMap />
      </div>
    </div>
  );
}
