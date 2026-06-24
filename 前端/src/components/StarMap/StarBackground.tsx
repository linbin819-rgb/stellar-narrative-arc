/** StarBackground – animated starry background for the star map. */

import { useMemo } from "react";

interface Star {
  cx: number;
  cy: number;
  r: number;
  opacity: number;
  delay: number;
}

export default function StarBackground({ width = 800, height = 600 }: { width?: number; height?: number }) {
  const stars: Star[] = useMemo(() => {
    const count = 150;
    return Array.from({ length: count }, () => ({
      cx: Math.random() * width,
      cy: Math.random() * height,
      r: Math.random() * 1.5 + 0.3,
      opacity: Math.random() * 0.8 + 0.2,
      delay: Math.random() * 3,
    }));
  }, [width, height]);

  return (
    <svg className="absolute inset-0 pointer-events-none" width={width} height={height}>
      <rect width={width} height={height} fill="#0a0a1a" />
      {stars.map((star, i) => (
        <circle
          key={i}
          cx={star.cx}
          cy={star.cy}
          r={star.r}
          fill="white"
          opacity={star.opacity}
          style={{ animation: `twinkle 3s ease-in-out ${star.delay}s infinite alternate` }}
        />
      ))}
      <style>{`
        @keyframes twinkle {
          0% { opacity: 0.2; }
          100% { opacity: 1; }
        }
      `}</style>
    </svg>
  );
}
