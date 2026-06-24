/** RelationEdge – D3.js edge styling for relationship lines. */

import type { SimulationLinkDatum } from "d3";

export interface RelationLinkDatum extends SimulationLinkDatum {
  source: any;
  target: any;
  affinity: number;
  relationship_type: string;
}

interface RelationEdgeProps {
  link: RelationLinkDatum;
}

export default function RelationEdge({ link }: RelationEdgeProps) {
  const affinity = link.affinity;
  // Color: red (negative) → gray (neutral) → green (positive)
  const r = affinity < 0 ? 255 : Math.round(180 + 75 * affinity);
  const g = affinity > 0 ? 255 : Math.round(180 - 75 * Math.abs(affinity));
  const b = 180 - Math.round(80 * Math.abs(affinity));
  const strokeColor = `rgb(${Math.max(0, Math.min(255, r))}, ${Math.max(0, Math.min(255, g))}, ${Math.max(0, Math.min(255, b))})`;
  const strokeWidth = 0.5 + Math.abs(affinity) * 2.5;

  // We render edges via SVG in the parent StarMap component; this is a stub
  // that defines shared styling constants.

  return null; // Rendered by D3 directly
}

export function edgeStyle(link: RelationLinkDatum): Record<string, unknown> {
  const affinity = link.affinity;
  const r = affinity < 0 ? 255 : Math.round(180 + 75 * affinity);
  const g = affinity > 0 ? 255 : Math.round(180 - 75 * Math.abs(affinity));
  const b = 180 - Math.round(80 * Math.abs(affinity));
  return {
    stroke: `rgb(${Math.max(0, Math.min(255, r))}, ${Math.max(0, Math.min(255, g))}, ${Math.max(0, Math.min(255, b))})`,
    strokeWidth: 0.5 + Math.abs(affinity) * 2.5,
    strokeOpacity: 0.4 + Math.abs(affinity) * 0.5,
  };
}
