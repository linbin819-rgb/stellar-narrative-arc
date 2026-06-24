/** Timeline – horizontal event timeline with zoom, color coding, and StarMap linkage. */

import { useEffect, useRef, useState } from "react";
import * as d3 from "d3";
import { useGameStore } from "../../store/gameStore";

// ── Event type → color mapping ─────────────────────────────────────

const EVENT_COLORS: Record<string, string> = {
  battle:     "#ef4444",   // red
  conflict:   "#ef4444",
  victory:    "#f59e0b",   // amber
  loss:       "#dc2626",   // dark red
  betrayal:   "#7c3aed",   // purple
  dialogue:   "#22c55e",   // green
  action:     "#3b82f6",   // blue
  discovery:  "#06b6d4",   // cyan
  socialise:  "#a855f7",   // magenta
  move:       "#64748b",   // slate
  plot_advance: "#fbbf24", // gold
  default:    "#6b7280",   // gray
};

function getEventColor(type: string): string {
  return EVENT_COLORS[type] ?? EVENT_COLORS.default;
}

// ── Zoom levels ────────────────────────────────────────────────────

type ZoomLevel = "day" | "week" | "month";

const ZOOM_TICK: Record<ZoomLevel, number> = {
  day:   1,
  week:  7,
  month: 30,
};

// ── Timeline component ─────────────────────────────────────────────

interface TimelineProps {
  worldId: string | undefined;
}

export default function Timeline({ worldId }: TimelineProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState<ZoomLevel>("day");
  const [hoveredEvent, setHoveredEvent] = useState<any>(null);
  const [hoverPos, setHoverPos] = useState({ x: 0, y: 0 });
  const [selectedChapter, setSelectedChapter] = useState<string>("all");
  const { events, chapters, loadEvents, loadChapters } = useGameStore();

  // Filter events by selected chapter
  const filteredEvents = (events || []).filter((ev: any) => {
    if (selectedChapter === "all") return true;
    const ch = (chapters || []).find((c: any) => c.index === parseInt(selectedChapter));
    return ch && ev.tick >= ch.start_tick && ev.tick <= ch.end_tick;
  });

  // Fetch events
  useEffect(() => {
    if (!worldId) return;
    loadEvents(worldId);
    loadChapters(worldId);
    const timer = setInterval(() => {
      loadEvents(worldId);
      loadChapters(worldId);
    }, 5000);
    return () => clearInterval(timer);
  }, [worldId]);

  // D3 timeline render
  useEffect(() => {
    if (!svgRef.current || !events?.length) return;
    const svg = d3.select(svgRef.current);
    const container = containerRef.current;
    if (!container) return;

    const W = container.clientWidth - 40;
    const H = 180;
    const M = { top: 30, right: 20, bottom: 40, left: 20 };
    const innerW = W - M.left - M.right;
    const innerH = H - M.top - M.bottom;

    svg.selectAll("*").remove();
    svg.attr("width", W).attr("height", H);

    const g = svg.append("g").attr("transform", `translate(${M.left},${M.top})`);

    // Sort events by tick
    const sorted = [...filteredEvents].sort((a: any, b: any) => a.tick - b.tick);
    if (!sorted.length) return;

    // Sample events to avoid overcrowded dots (max ~40 dots)
    const step = Math.max(1, Math.floor(sorted.length / 40));
    const displayEvents = sorted.filter((_: any, i: number) => i % step === 0);

    const minTick = 1;  // always start from T1
    const maxTick = sorted[sorted.length - 1].tick;
    const tickStep = ZOOM_TICK[zoom];
    // X scale
    const x = d3.scaleLinear()
      .domain([minTick, Math.max(maxTick, minTick + tickStep)])
      .range([0, innerW]);

    // Draw baseline
    g.append("line")
      .attr("x1", 0).attr("y1", innerH / 2)
      .attr("x2", innerW).attr("y2", innerH / 2)
      .attr("stroke", "#374151").attr("stroke-width", 2);

    // Tick marks
    const ticks = d3.range(minTick, Math.max(maxTick, minTick + tickStep) + 1, tickStep);
    g.selectAll(".tick-mark")
      .data(ticks).enter()
      .append("line")
      .attr("x1", d => x(d)).attr("y1", innerH / 2 - 5)
      .attr("x2", d => x(d)).attr("y2", innerH / 2 + 5)
      .attr("stroke", "#4b5563").attr("stroke-width", 1);

    // Tick labels
    g.selectAll(".tick-label")
      .data(ticks).enter()
      .append("text")
      .attr("x", d => x(d)).attr("y", innerH / 2 + 20)
      .attr("text-anchor", "middle")
      .attr("fill", "#9ca3af").attr("font-size", "10px")
      .text(d => `T${d}`);

    // Events as circles (sampled for readability)
    const dots = g.selectAll(".event-dot")
      .data(displayEvents).enter()
      .append("circle")
      .attr("class", "event-dot")
      .attr("cx", (d: any) => x(d.tick))
      .attr("cy", innerH / 2)
      .attr("r", (d: any) => 4 + (d.importance || 1) * 2)
      .attr("fill", (d: any) => getEventColor(d.event_type))
      .attr("stroke", "#1f2937")
      .attr("stroke-width", 1.5)
      .attr("opacity", 0.85)
      .style("cursor", "pointer");
    // Hover and click - D3 standard .on() with bound datum
    dots.on("mouseover", function(event: any, d: any) {
      const [mx, my] = d3.pointer(event, svg.node());
      setHoveredEvent(d);
      setHoverPos({ x: mx + M.left, y: my + M.top - 10 });
      d3.select(this).attr("r", 6 + (d.importance || 1) * 3).attr("opacity", 1);
    });
    dots.on("mouseout", function(_event: any, _d: any) {
      setHoveredEvent(null);
      d3.select(this).attr("r", 4 + (_d.importance || 1) * 2).attr("opacity", 0.85);
    });
    dots.on("click", function(_event: any, d: any) {
      window.dispatchEvent(new CustomEvent("timeline-jump", { detail: { tick: d.tick } }));
    });
    // Chapter backgrounds
    if (chapters?.length) {
      const sortedCh = [...chapters].sort((a: any, b: any) => a.index - b.index);
      g.selectAll(".chapter-bg")
        .data(sortedCh).enter()
        .append("rect")
        .attr("x", (d: any) => x(d.start_tick))
        .attr("y", 0)
        .attr("width", (d: any) => Math.max(x(d.end_tick) - x(d.start_tick), 10))
        .attr("height", innerH)
        .attr("fill", (d: any) => d3.schemeSet3[d.index % 12])
        .attr("opacity", 0.08)
        .attr("rx", 4);
    }

  }, [events, chapters, zoom]);

  // Navigate to chapter
  const jumpToChapter = (chapterIndex: number) => {
    window.dispatchEvent(new CustomEvent("timeline-jump", { detail: { chapter: chapterIndex } }));
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500 uppercase tracking-wider">📅 时间线</span>
          <span className="text-xs text-gray-600">({filteredEvents.length}/{events?.length || 0} 事件)</span>
          <select
            value={selectedChapter}
            onChange={e => setSelectedChapter(e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded px-1.5 py-0.5 text-[10px] text-gray-300 focus:outline-none focus:border-purple-600"
          >
            <option value="all">全部章节</option>
            {(chapters || []).sort((a: any, b: any) => a.index - b.index).map((ch: any) => (
              <option key={ch.id} value={String(ch.index)}>第{ch.index}章{ch.title ? `: ${ch.title}` : ''}</option>
            ))}
          </select>
        </div>
        <div className="flex gap-1">
          {(["day", "week", "month"] as ZoomLevel[]).map((z) => (
            <button
              key={z}
              onClick={() => setZoom(z)}
              className={`px-2 py-0.5 text-xs rounded ${
                zoom === z
                  ? "bg-purple-700 text-white"
                  : "bg-gray-800 text-gray-400 hover:bg-gray-700"
              }`}
            >
              {z === "day" ? "日" : z === "week" ? "周" : "月"}
            </button>
          ))}
        </div>
      </div>

      {/* D3 SVG */}
      <div ref={containerRef} className="relative overflow-x-auto">
        <svg ref={svgRef} className="block" style={{ minWidth: "100%" }} />

        {/* Hover tooltip */}
        {hoveredEvent && (
          <div
            className="absolute bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-xs shadow-xl pointer-events-none z-50"
            style={{
              left: hoverPos.x,
              top: hoverPos.y - 80,
              transform: "translateX(-50%)",
              maxWidth: "300px",
            }}
          >
            <div className="flex items-center gap-2 mb-1">
              <span
                className="w-2 h-2 rounded-full inline-block"
                style={{ backgroundColor: getEventColor(hoveredEvent.event_type) }}
              />
              <span className="text-gray-400">T{hoveredEvent.tick}</span>
              <span className="text-gray-500 uppercase text-[10px]">{hoveredEvent.event_type}</span>
              <span className="text-yellow-500 ml-auto">{"★".repeat(hoveredEvent.importance || 1)}</span>
            </div>
            <div className="text-gray-200 leading-tight">
              {(hoveredEvent.content || hoveredEvent.summary || "").slice(0, 120)}
            </div>
            <div className="text-gray-500 text-[10px] mt-1">点击跳转到该事件</div>
          </div>
        )}
      </div>

      {/* Chapter quick nav */}
      {chapters && chapters.length > 0 && (
        <div className="flex gap-1 px-4 py-2 border-t border-gray-800 overflow-x-auto">
          {[...chapters]
            .sort((a: any, b: any) => a.index - b.index)
            .map((ch: any) => (
              <button
                key={ch.id}
                onClick={() => jumpToChapter(ch.index)}
                className="px-2 py-0.5 text-[10px] bg-gray-800 hover:bg-purple-900/50 rounded whitespace-nowrap text-gray-400 hover:text-purple-300 transition-colors"
              >
                {ch.title || `第${ch.index}章`}
              </button>
            ))}
        </div>
      )}
    </div>
  );
}
