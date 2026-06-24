/** CharacterNode – D3.js force-directed graph node for a character. */

import { useGameStore } from "../../store/gameStore";
import type { SimulationNodeDatum } from "d3";

export interface CharacterNodeDatum extends SimulationNodeDatum {
  id: string;
  name: string;
  status: string;
  faction_id: string;
  extraversion: number;
  agreeableness: number;
}

interface CharacterNodeProps {
  node: CharacterNodeDatum;
  onDragStart: (event: any, d: CharacterNodeDatum) => void;
  onDrag: (event: any, d: CharacterNodeDatum) => void;
  onDragEnd: (event: any, d: CharacterNodeDatum) => void;
}

const FACTION_COLORS: Record<string, string> = {
  "": "#60a5fa", // blue
  protagonist: "#34d399", // green
  antagonist: "#f87171", // red
  neutral: "#a78bfa", // purple
};

export default function CharacterNode({ node, onDragStart, onDrag, onDragEnd }: CharacterNodeProps) {
  const selectCharacter = useGameStore((s) => s.selectCharacter);

  const color = FACTION_COLORS[node.faction_id] ?? FACTION_COLORS[""];
  const radius = 8 + node.extraversion * 12;

  return (
    <g>
      <circle
        r={radius}
        fill={color}
        fillOpacity={0.8}
        stroke={node.status === "dead" ? "#ef4444" : color}
        strokeWidth={node.status === "dead" ? 2 : 1}
        className="cursor-pointer transition-all hover:fill-opacity-100"
        onMouseDown={(e) => onDragStart(e, node)}
        onMouseMove={(e) => onDrag?.(e, node)}
        onMouseUp={(e) => onDragEnd(e, node)}
        onClick={() => selectCharacter(node.id)}
      />
      <text
        dx={radius + 4}
        dy={4}
        className="text-xs fill-gray-300 pointer-events-none select-none"
      >
        {node.name}
      </text>
    </g>
  );
}
