import { useEffect } from "react";
import { useOpsDashboard } from "../viewmodels/useOpsDashboard";
import type { FormType } from "../models/types";

const FORM_TYPES: FormType[] = ["site_application", "merchant_info", "product", "report"];

export default function OpsDashboard() {
  const { stats, logs, filters, setFilters, loading, error, loadStats, loadLogs } =
    useOpsDashboard();

  useEffect(() => {
    loadStats();
    loadLogs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="page">
      <h1>运营后台</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <h2>提交成功率</h2>
      <table>
        <thead>
          <tr>
            <th>Form type</th>
            <th>Total</th>
            <th>Success</th>
            <th>Success rate</th>
          </tr>
        </thead>
        <tbody>
          {stats.map((s) => (
            <tr key={s.form_type}>
              <td>{s.form_type}</td>
              <td>{s.total}</td>
              <td>{s.success}</td>
              <td>{(s.success_rate * 100).toFixed(1)}%</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>提交日志</h2>
      <div>
        <label>
          Form type
          <select
            value={filters.form_type ?? ""}
            onChange={(e) => {
              const next = { ...filters, form_type: (e.target.value || undefined) as FormType | undefined };
              setFilters(next);
              loadLogs(next);
            }}
          >
            <option value="">All</option>
            {FORM_TYPES.map((ft) => (
              <option key={ft} value={ft}>
                {ft}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading && <p>Loading…</p>}
      <table>
        <thead>
          <tr>
            <th>Form type</th>
            <th>Merchant</th>
            <th>Success</th>
            <th>Error</th>
            <th>Created</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((log) => (
            <tr key={log.id}>
              <td>{log.form_type}</td>
              <td>{log.merchant_id}</td>
              <td>{log.success ? "✓" : "✗"}</td>
              <td>{log.error_message ?? "—"}</td>
              <td>{new Date(log.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
