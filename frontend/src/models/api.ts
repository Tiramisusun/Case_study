import type {
  Bounds,
  ClusterPoint,
  FormType,
  MerchantInfoForm,
  Product,
  Report,
  SiteApplication,
  SubmissionLog,
} from "./types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${init?.method ?? "GET"} ${path} failed (${res.status}): ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  submitMerchantInfo: (payload: Omit<MerchantInfoForm, "id" | "status" | "created_at">) =>
    request<MerchantInfoForm>("/merchant-info", { method: "POST", body: JSON.stringify(payload) }),

  submitSiteApplication: (payload: Omit<SiteApplication, "id" | "status" | "created_at">) =>
    request<SiteApplication>("/site-applications", { method: "POST", body: JSON.stringify(payload) }),

  submitProduct: (payload: Omit<Product, "id" | "created_at">) =>
    request<Product>("/products", { method: "POST", body: JSON.stringify(payload) }),

  submitReport: (payload: Omit<Report, "id" | "created_at">) =>
    request<Report>("/reports", { method: "POST", body: JSON.stringify(payload) }),

  listReports: (merchantId: string) => request<Report[]>(`/reports?merchant_id=${merchantId}`),

  listForms: (params: { form_type?: FormType; status?: string } = {}) => {
    const qs = new URLSearchParams(params as Record<string, string>).toString();
    return request<Array<MerchantInfoForm | SiteApplication | Product>>(`/forms?${qs}`);
  },

  getSubmissionStats: (formType?: FormType) =>
    request<{ form_type: FormType; total: number; success: number; success_rate: number }[]>(
      `/submission-logs/stats${formType ? `?form_type=${formType}` : ""}`
    ),

  listSubmissionLogs: (params: { form_type?: FormType; success?: boolean } = {}) => {
    const qs = new URLSearchParams(params as Record<string, string>).toString();
    return request<SubmissionLog[]>(`/submission-logs?${qs}`);
  },

  getClusters: (bounds: Bounds, zoom: number, signal?: AbortSignal) => {
    const qs = new URLSearchParams({
      min_lat: String(bounds.min_lat),
      min_lng: String(bounds.min_lng),
      max_lat: String(bounds.max_lat),
      max_lng: String(bounds.max_lng),
      zoom: String(zoom),
    }).toString();
    return request<ClusterPoint[]>(`/site-applications/clusters?${qs}`, { signal });
  },
};
