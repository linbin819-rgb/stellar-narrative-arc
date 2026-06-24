/** StarMap – relationship force-directed graph page. */

import { useEffect } from "react";
import { useParams } from "react-router-dom";
import { useGameStore } from "../store/gameStore";
import StarMapComponent from "../components/StarMap/StarMap";
import { useI18n } from "../i18n";

export default function StarMap() {
  const { t } = useI18n();
  const { id } = useParams<{ id: string }>();
  const { loadWorld, loadCharacters, loadWorlds } = useGameStore();

  useEffect(() => {
    if (id) {
      loadWorld(id);
      loadCharacters(id);
    }
  }, [id, loadWorld, loadCharacters]);

  return (
    <div className="h-full flex flex-col">
      <h1 className="text-xl font-bold text-white mb-4">{t("starmap.title")}</h1>
      <div className="flex-1 min-h-0">
        <StarMapComponent />
      </div>
    </div>
  );
}
