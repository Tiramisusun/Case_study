import { useCallback, useRef, useState } from "react";
import { api } from "../models/api";
import type { Bounds, ClusterPoint } from "../models/types";

const DEBOUNCE_MS = 300;

function cacheKey(bounds: Bounds, zoom: number): string {
  return `${bounds.min_lat.toFixed(4)},${bounds.min_lng.toFixed(4)},${bounds.max_lat.toFixed(4)},${bounds.max_lng.toFixed(4)},${zoom}`;
}

export function useClusters() {
  const [clusters, setClusters] = useState<ClusterPoint[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cacheRef = useRef(new Map<string, ClusterPoint[]>());
  const timerRef = useRef<ReturnType<typeof setTimeout>>();
  const abortRef = useRef<AbortController | null>(null);

  const fetchClusters = useCallback(async (bounds: Bounds, zoom: number) => {
    const key = cacheKey(bounds, zoom);
    const cached = cacheRef.current.get(key);
    if (cached) {
      setClusters(cached);
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    try {
      const result = await api.getClusters(bounds, zoom, controller.signal);
      cacheRef.current.set(key, result);
      setClusters(result);
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  const onBoundsChange = useCallback(
    (bounds: Bounds, zoom: number) => {
      if (timerRef.current) clearTimeout(timerRef.current);
      timerRef.current = setTimeout(() => {
        fetchClusters(bounds, zoom);
      }, DEBOUNCE_MS);
    },
    [fetchClusters]
  );

  return { clusters, loading, error, onBoundsChange };
}
