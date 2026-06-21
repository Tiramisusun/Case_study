import { useCallback, useState } from "react";
import { api } from "../models/api";
import type { Report } from "../models/types";

export function useReports() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (merchantId: string) => {
    setLoading(true);
    setError(null);
    try {
      setReports(await api.listReports(merchantId));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  const submit = useCallback(async (payload: Omit<Report, "id" | "created_at">) => {
    setError(null);
    try {
      const report = await api.submitReport(payload);
      setReports((prev) => [report, ...prev]);
    } catch (err) {
      setError((err as Error).message);
    }
  }, []);

  return { reports, loading, error, load, submit };
}
