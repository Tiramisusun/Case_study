import { FormEvent, useState } from "react";
import { useReports } from "../viewmodels/useReports";

export default function ReportsPage() {
  const { reports, loading, error, load, submit } = useReports();
  const [merchantId, setMerchantId] = useState("");
  const [period, setPeriod] = useState("");
  const [revenue, setRevenue] = useState("");
  const [orders, setOrders] = useState("");

  const handleLoad = (e: FormEvent) => {
    e.preventDefault();
    load(merchantId);
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    submit({
      merchant_id: merchantId,
      period,
      metrics: { revenue: parseFloat(revenue), orders: parseInt(orders, 10) },
    });
  };

  return (
    <div className="page">
      <h1>商户报表</h1>

      <form onSubmit={handleLoad}>
        <label>
          Merchant ID
          <input value={merchantId} onChange={(e) => setMerchantId(e.target.value)} required />
        </label>
        <button type="submit">Load reports</button>
      </form>

      <form onSubmit={handleSubmit}>
        <h2>提交报表</h2>
        <label>
          Period (YYYY-MM)
          <input value={period} onChange={(e) => setPeriod(e.target.value)} required />
        </label>
        <label>
          Revenue
          <input value={revenue} onChange={(e) => setRevenue(e.target.value)} required />
        </label>
        <label>
          Orders
          <input value={orders} onChange={(e) => setOrders(e.target.value)} required />
        </label>
        <button type="submit">Submit</button>
      </form>

      {loading && <p>Loading…</p>}
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <table>
        <thead>
          <tr>
            <th>Period</th>
            <th>Revenue</th>
            <th>Orders</th>
            <th>Created</th>
          </tr>
        </thead>
        <tbody>
          {reports.map((r) => (
            <tr key={r.id}>
              <td>{r.period}</td>
              <td>{r.metrics.revenue}</td>
              <td>{r.metrics.orders}</td>
              <td>{new Date(r.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
