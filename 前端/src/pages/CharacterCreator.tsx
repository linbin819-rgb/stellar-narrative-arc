/** CharacterCreator – manage characters in a world. */

import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useGameStore } from "../store/gameStore";
import CharacterForm from "../components/CharacterForm";
import { useI18n } from "../i18n";

export default function CharacterCreator() {
  const { t } = useI18n();
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { characters, loadCharacters } = useGameStore();
  const [showForm, setShowForm] = useState(false);

  useEffect(() => {
    if (id && id !== "undefined") loadCharacters(id);
  }, [id, loadCharacters]);

  // Invalid world id → go back
  if (!id || id === "undefined") {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-400 space-y-4">
        <p className="text-lg">{t('error.worldNotFound')}</p>
        <button onClick={() => navigate('/')} className="px-4 py-2 bg-cyan-700 hover:bg-cyan-600 rounded-md text-sm">
          {t('common.back')}
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-white">{t("character.create")}</h1>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-3 py-1.5 bg-cyan-700 hover:bg-cyan-600 rounded-md text-sm transition-colors"
        >
          {showForm ? t("character.closeForm") : t("character.newBtn")}
        </button>
      </div>

      {showForm && id && (
        <CharacterForm
          worldId={id}
          onSaved={() => setShowForm(false)}
        />
      )}

      {/* Character grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {characters.length === 0 ? (
          <p className="text-gray-600 text-sm col-span-full">{t("character.noCharacters")}</p>
        ) : (
          characters.map((char) => (
            <div
              key={char.id}
              className="bg-gray-900 border border-gray-800 rounded-lg p-3 space-y-2 hover:border-gray-700 transition-colors"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-medium text-gray-200 text-sm">{char.name}</h3>
                <span
                  className={`text-xs px-1.5 py-0.5 rounded ${
                    char.status === "alive"
                      ? "bg-green-900/40 text-green-400"
                      : "bg-red-900/40 text-red-400"
                  }`}
                >
                  {char.status === "alive" ? t("character.status.alive") : t("character.status.dead")}
                </span>
              </div>
              {char.title && (
                <p className="text-xs text-gray-500 italic">{char.title}</p>
              )}
              <div className="flex flex-wrap gap-1">
                {(["openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism"] as const).map(
                  (trait) => (
                    <span
                      key={trait}
                      className="text-xs bg-gray-800 text-gray-400 px-1.5 py-0.5 rounded"
                    >
                      {trait[0].toUpperCase()}:{(char[trait] * 100).toFixed(0)}
                    </span>
                  )
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
