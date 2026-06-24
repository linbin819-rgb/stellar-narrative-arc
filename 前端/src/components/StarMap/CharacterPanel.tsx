/** CharacterPanel – slide-out detail panel for a selected character. */

import { useGameStore } from "../../store/gameStore";
import { useI18n } from "../../i18n";

export default function CharacterPanel() {
  const { t } = useI18n();
  const characters = useGameStore((s) => s.characters);
  const selectedId = useGameStore((s) => s.selectedCharacter);
  const selectCharacter = useGameStore((s) => s.selectCharacter);

  const char = characters.find((c) => c.id === selectedId);

  if (!char) return null;

  const OCEAN = [
    { label: t("character.openness"), value: char.openness },
    { label: t("character.conscientiousness"), value: char.conscientiousness },
    { label: t("character.extraversion"), value: char.extraversion },
    { label: t("character.agreeableness"), value: char.agreeableness },
    { label: t("character.neuroticism"), value: char.neuroticism },
  ];

  return (
    <div className="fixed right-0 top-0 h-full w-80 bg-gray-900 border-l border-gray-800 shadow-2xl p-5 overflow-y-auto z-50">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-bold text-cyan-400">{char.name}</h2>
        <button
          onClick={() => selectCharacter(null)}
          className="text-gray-500 hover:text-gray-300 text-xl"
        >
          ✕
        </button>
      </div>

      <div className="space-y-3 text-sm">
        {char.title && (
          <p className="text-gray-400 italic">{char.title}</p>
        )}
        <div className="grid grid-cols-2 gap-2 text-xs text-gray-500">
          <span>{t("age")}: {char.age}</span>
          <span>{t("gender")}: {char.gender || "—"}</span>
          <span>{t("character.status")}: {char.status}</span>
          <span>{t("location")}: {char.location || "—"}</span>
        </div>

        <div className="border-t border-gray-800 pt-3">
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-2">OCEAN</h3>
          {OCEAN.map((trait) => (
            <div key={trait.label} className="flex items-center gap-2 mb-1">
              <span className="w-28 text-gray-400">{trait.label}</span>
              <div className="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-cyan-600 rounded-full transition-all"
                  style={{ width: `${trait.value * 100}%` }}
                />
              </div>
              <span className="text-gray-500 w-8 text-right">{trait.value.toFixed(2)}</span>
            </div>
          ))}
        </div>

        {char.backstory && (
          <div className="border-t border-gray-800 pt-3">
            <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">{t("backstory")}</h3>
            <p className="text-gray-400 text-xs leading-relaxed">{char.backstory}</p>
          </div>
        )}
      </div>
    </div>
  );
}
