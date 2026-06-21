export type UUID = string;

export type FormType = "site_application" | "merchant_info" | "product" | "report";

export type MerchantInfoStatus = "pending" | "approved" | "rejected";
export type ApplicationStatus = "pending" | "approved" | "rejected";

export interface Merchant {
  id: UUID;
  name: string;
  created_at: string;
}

export interface MerchantInfoForm {
  id: UUID;
  merchant_id: UUID;
  business_name: string;
  license_no: string;
  contact: string;
  status: MerchantInfoStatus;
  created_at: string;
}

export interface SiteApplication {
  id: UUID;
  merchant_id: UUID;
  lat: number;
  lng: number;
  address: string;
  status: ApplicationStatus;
  created_at: string;
}

export interface Product {
  id: UUID;
  merchant_id: UUID;
  name: string;
  category: string;
  price: number;
  created_at: string;
}

export interface Report {
  id: UUID;
  merchant_id: UUID;
  period: string;
  metrics: Record<string, number>;
  created_at: string;
}

export interface SubmissionLog {
  id: UUID;
  form_type: FormType;
  merchant_id: string;
  success: boolean;
  error_message: string | null;
  created_at: string;
}

export interface Bounds {
  min_lat: number;
  min_lng: number;
  max_lat: number;
  max_lng: number;
}

export interface ClusterPoint {
  lat: number;
  lng: number;
  count: number;
}
