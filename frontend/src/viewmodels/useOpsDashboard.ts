import { useCallback, useState } from "react";
import { api } from "../models/api";
import type { FormType, SubmissionLog } from "../models/types";

interface StatRow {
  form_type: FormType;
  total: number;
  success: number;
  success_rate: number;
}

export function useOpsDashboard() {
  const [stats, setStats] = useState<StatRow[]>([]);
  const [logs, setLogs] = useState<SubmissionLog[]>([]);
  const [filters, setFilters] = useState<{ form_type?: FormType; success?: boolean }>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setStats(await api.getSubmissionStats());
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadLogs = useCallback(async (nextFilters: typeof filters = filters) => {
    setLoading(true);
    setError(null);
    try {
      setLogs(await api.listSubmissionLogs(nextFilters));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  return { stats, logs, filters, setFilters, loading, error, loadStats, loadLogs };
}
