/** CharacterForm – form for creating/editing characters with OCEAN sliders. */

import { useState } from "react";
import { useGameStore } from "../store/gameStore";
import type { Character } from "../types";
import { useI18n } from "../i18n";

interface CharacterFormProps {
  worldId: string;
  initialData?: Partial<Character>;
  onSaved?: (char: Character) => void;
}

export default function CharacterForm({ worldId, initialData, onSaved }: CharacterFormProps) {
  const { t } = useI18n();
  const createCharacter = useGameStore((s) => s.createCharacter);
  const getArchetypePreset = useGameStore((s) => s.getArchetypePreset);
  const [name, setName] = useState(initialData?.name ?? "");
  const [age, setAge] = useState(initialData?.age ?? 25);
  const [gender, setGender] = useState(initialData?.gender ?? "");
  const [title, setTitle] = useState(initialData?.title ?? "");
  const [backstory, setBackstory] = useState(initialData?.backstory ?? "");
  const [roleArchetype, setRoleArchetype] = useState(initialData?.role_archetype ?? "");
  const [coreValues, setCoreValues] = useState((initialData?.core_values ?? []).join(", "));
  const [coreFears, setCoreFears] = useState((initialData?.core_fears ?? []).join(", "));
  const [coreDesires, setCoreDesires] = useState((initialData?.core_desires ?? []).join(", "));
  const [speechStyle, setSpeechStyle] = useState(initialData?.speech_style ?? "");
  const [ocean, setOcean] = useState({
    openness: initialData?.openness ?? 0.5,
    conscientiousness: initialData?.conscientiousness ?? 0.5,
    extraversion: initialData?.extraversion ?? 0.5,
    agreeableness: initialData?.agreeableness ?? 0.5,
    neuroticism: initialData?.neuroticism ?? 0.5,
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [modelProvider, setModelProvider] = useState(initialData?.model_provider ?? "deepseek");
  const [apiKey, setApiKey] = useState("");

  const handleSave = async () => {
    if (!name.trim()) return;
    if (!worldId || worldId === "undefined") {
      setError("Invalid world ID");
      return;
    }
    setSaving(true);
    setError("");
    try {
      if (apiKey.trim()) {
        await fetch('/api/v1/settings/api-key', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ provider: modelProvider, api_key: apiKey.trim() }),
        });
      }
      const char = await createCharacter(worldId, {
        name,
        age,
        gender,
        title,
        backstory,
        model_provider: modelProvider,
        role_archetype: roleArchetype,
        core_values: coreValues.split(",").map(s => s.trim()).filter(Boolean),
        core_fears: coreFears.split(",").map(s => s.trim()).filter(Boolean),
        core_desires: coreDesires.split(",").map(s => s.trim()).filter(Boolean),
        speech_style: speechStyle,
        ...ocean,
      });
      onSaved?.(char);
      setName("");
      setAge(25);
      setGender("");
      setTitle("");
      setBackstory("");
      setRoleArchetype("");
      setCoreValues("");
      setCoreFears("");
      setCoreDesires("");
      setSpeechStyle("");
      setOcean({ openness: 0.5, conscientiousness: 0.5, extraversion: 0.5, agreeableness: 0.5, neuroticism: 0.5 });
    } catch (e: any) {
      setError(e.message || String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleArchetypeChange = async (key: string) => {
    setRoleArchetype(key);
    if (!key) return;
    try {
      const preset = await getArchetypePreset(key);
      if (preset) {
        setOcean({
          openness: preset.openness ?? 0.5,
          conscientiousness: preset.conscientiousness ?? 0.5,
          extraversion: preset.extraversion ?? 0.5,
          agreeableness: preset.agreeableness ?? 0.5,
          neuroticism: preset.neuroticism ?? 0.5,
        });
        setCoreValues((preset.core_values ?? []).join(", "));
        setCoreFears((preset.core_fears ?? []).join(", "));
        setCoreDesires((preset.core_desires ?? []).join(", "));
        setSpeechStyle(preset.speech_style ?? "");
        if (!title && preset.title_hint) setTitle(preset.title_hint);
      }
    } catch (e) {
      console.error("Failed to load archetype preset:", e);
    }
  };

  const OCEAN_LABELS: [string, keyof typeof ocean][] = [
    [t("character.openness"), "openness"],
    [t("character.conscientiousness"), "conscientiousness"],
    [t("character.extraversion"), "extraversion"],
    [t("character.agreeableness"), "agreeableness"],
    [t("character.neuroticism"), "neuroticism"],
  ];

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-4">
      <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
        {initialData ? t("character.editTitle") : t("character.createTitle")}
      </h3>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.name")}</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.age")}</label>
          <input
            type="number"
            value={age}
            onChange={(e) => setAge(Number(e.target.value))}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.gender")}</label>
          <input
            type="text"
            value={gender}
            onChange={(e) => setGender(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.title")}</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
      </div>

      <div>
        <label className="block text-xs text-gray-500 mb-1">{t("character.backstory")}</label>
        <textarea
          value={backstory}
          onChange={(e) => setBackstory(e.target.value)}
          rows={3}
          className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600 resize-none"
        />
      </div>

      {/* Archetype Preset Selector */}
      <div className="border-t border-gray-800 pt-3">
        <label className="block text-xs text-gray-500 uppercase tracking-wider mb-2">{t("character.archetype")}</label>
        <select
          value={roleArchetype}
          onChange={(e) => handleArchetypeChange(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
        >
          <option value="">{t("character.archetypePlaceholder")}</option>
          <option value="hero">{t("character.archetype.hero")}</option>
          <option value="villain">{t("character.archetype.villain")}</option>
          <option value="sage">{t("character.archetype.sage")}</option>
          <option value="jester">{t("character.archetype.jester")}</option>
          <option value="commoner">{t("character.archetype.commoner")}</option>
        </select>
      </div>

      {/* Personality Extras */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.coreValues")}</label>
          <input
            type="text"
            value={coreValues}
            onChange={(e) => setCoreValues(e.target.value)}
            placeholder={t("character.coreValuesPlaceholder")}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.coreFears")}</label>
          <input
            type="text"
            value={coreFears}
            onChange={(e) => setCoreFears(e.target.value)}
            placeholder={t("character.coreFearsPlaceholder")}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.coreDesires")}</label>
          <input
            type="text"
            value={coreDesires}
            onChange={(e) => setCoreDesires(e.target.value)}
            placeholder={t("character.coreDesiresPlaceholder")}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t("character.speechStyle")}</label>
          <input
            type="text"
            value={speechStyle}
            onChange={(e) => setSpeechStyle(e.target.value)}
            placeholder={t("character.speechStylePlaceholder")}
            className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
          />
        </div>
      </div>

      <div className="space-y-2">
        <p className="text-xs text-gray-500 uppercase tracking-wider">{t("character.personality")}</p>
        {OCEAN_LABELS.map(([label, key]) => (
          <div key={key} className="flex items-center gap-3">
            <span className="text-xs text-gray-400 w-28 shrink-0">{label}</span>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={ocean[key]}
              onChange={(e) => setOcean((o) => ({ ...o, [key]: Number(e.target.value) }))}
              className="flex-1 accent-cyan-500"
            />
            <span className="text-xs text-gray-500 w-8 text-right">{ocean[key].toFixed(2)}</span>
          </div>
        ))}
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-800 text-red-300 text-xs rounded px-3 py-2">
          {t('common.error')}: {error}
        </div>
      )}
      {/* Model & API Key */}
      <div className="border-t border-gray-800 pt-3 mt-3">
        <p className="text-xs text-gray-500 uppercase tracking-wider mb-2">{t('character.modelSettings')}</p>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs text-gray-500 mb-1">{t('character.modelProvider')}</label>
            <select
              value={modelProvider}
              onChange={(e) => setModelProvider(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
            >
              <option value="deepseek">DeepSeek (¥)</option>
              <option value="openai">OpenAI (GPT-4o-mini)</option>
              <option value="gemini">Google Gemini (免费)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-1">API Key</label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="留空则使用全局配置"
              className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-cyan-600"
            />
          </div>
        </div>
      </div>

      <button
        onClick={handleSave}
        disabled={saving || !name.trim()}
        className="w-full px-3 py-2 bg-cyan-700 hover:bg-cyan-600 disabled:bg-gray-700 disabled:text-gray-500 rounded-md text-sm font-medium transition-colors"
      >
        {saving ? t("character.saving") : initialData ? t("character.updateBtn") : t("character.saveBtn")}
      </button>
    </div>
  );
}
