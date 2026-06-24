/** useGameLoop – calls a callback at a given interval (in ms). */

import { useEffect, useRef } from "react";

export function useGameLoop(callback: () => void, intervalMs: number) {
  const savedCallback = useRef(callback);

  // Remember the latest callback
  useEffect(() => {
    savedCallback.current = callback;
  }, [callback]);

  // Set up the interval
  useEffect(() => {
    if (intervalMs <= 0) return;

    const id = setInterval(() => {
      savedCallback.current();
    }, intervalMs);

    return () => clearInterval(id);
  }, [intervalMs]);
}
