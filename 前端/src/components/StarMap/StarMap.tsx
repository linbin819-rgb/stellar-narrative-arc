/** StarMap – D3.js force-directed relationship graph. */

import { useEffect, useRef, useState, useCallback } from "react";
import * as d3 from "d3";
import { useGameStore } from "../../store/gameStore";
import StarBackground from "./StarBackground";
import CharacterPanel from "./CharacterPanel";
import type { CharacterNodeDatum } from "./CharacterNode";
import { edgeStyle } from "./RelationEdge";
import { useI18n } from "../../i18n";

export default function StarMap() {
  const { t } = useI18n();
  const svgRef = useRef<SVGSVGElement>(null);
  const characters = useGameStore((s) => s.characters);
  const relationships = useGameStore((s) => s.relationships);
  const [dimensions, setDimensions] = useState({ width: 800, height: 600 });

  // Resize observer
  useEffect(() => {
    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        setDimensions({ width, height });
      }
    });
    const container = svgRef.current?.parentElement;
    if (container) observer.observe(container);
    return () => observer.disconnect();
  }, []);

  // D3 force simulation
  useEffect(() => {
    if (!svgRef.current || characters.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll(".links").remove();
    svg.selectAll(".nodes").remove();

    const { width, height } = dimensions;

    // Build nodes
    const nodes: CharacterNodeDatum[] = characters.map((c) => ({
      id: c.id,
      name: c.name,
      status: c.status,
      faction_id: c.faction_id,
      extraversion: c.extraversion,
      agreeableness: c.agreeableness,
    }));

    // Build links from relationships
    const links = relationships
      .filter((r: any) => r.affinity !== 0)
      .map((r: any) => ({
        source: r.character_a,
        target: r.character_b,
        affinity: r.affinity,
        relationship_type: r.relationship_type,
      }));

    const simulation = d3
      .forceSimulation(nodes)
      .force(
        "link",
        d3
          .forceLink(links)
          .id((d: any) => d.id)
          .distance(120)
      )
      .force("charge", d3.forceManyBody().strength(-200))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide(20));

    // Links group
    const linkGroup = svg.append("g").attr("class", "links");
    const linkElements = linkGroup
      .selectAll("line")
      .data(links)
      .enter()
      .append("line")
      .attr("stroke", (d: any) => edgeStyle(d).stroke as string)
      .attr("stroke-width", (d: any) => edgeStyle(d).strokeWidth as number)
      .attr("stroke-opacity", (d: any) => (edgeStyle(d).strokeOpacity ?? 0.5) as number);

    // Nodes group
    const nodeGroup = svg.append("g").attr("class", "nodes");
    const nodeElements = nodeGroup
      .selectAll("g")
      .data(nodes)
      .enter()
      .append("g")
      .call(
        d3
          .drag<SVGGElement, CharacterNodeDatum>()
          .on("start", (event, d) => {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on("drag", (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on("end", (event, d) => {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          }) as any
      );

    nodeElements
      .append("circle")
      .attr("r", (d) => 6 + d.extraversion * 10)
      .attr("fill", (d) => (d.status === "dead" ? "#ef4444" : "#60a5fa"))
      .attr("fill-opacity", 0.7)
      .attr("stroke", (d) => (d.status === "dead" ? "#ef4444" : "#60a5fa"))
      .attr("stroke-width", 1.5);

    nodeElements
      .append("text")
      .text((d) => d.name)
      .attr("dx", 14)
      .attr("dy", 4)
      .attr("fill", "#d1d5db")
      .attr("font-size", 11)
      .attr("class", "pointer-events-none select-none");

    simulation.on("tick", () => {
      linkElements
        .attr("x1", (d: any) => d.source.x)
        .attr("y1", (d: any) => d.source.y)
        .attr("x2", (d: any) => d.target.x)
        .attr("y2", (d: any) => d.target.y);
      nodeElements.attr("transform", (d: any) => `translate(${d.x},${d.y})`);
    });

    return () => {
      simulation.stop();
    };
  }, [characters, relationships, dimensions]);

  return (
    <div className="relative w-full h-full min-h-[500px] overflow-hidden bg-black/30 rounded-lg">
      <StarBackground width={dimensions.width} height={dimensions.height} />
      <svg
        ref={svgRef}
        width={dimensions.width}
        height={dimensions.height}
        className="relative z-10"
      />
      <CharacterPanel />
    </div>
  );
}
