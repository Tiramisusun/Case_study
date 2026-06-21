import { useCallback, useState } from "react";
import { api } from "../models/api";
import type { MerchantInfoForm, Product, SiteApplication } from "../models/types";

export type OnboardingStep = "info" | "site" | "products";

interface OnboardingState {
  step: OnboardingStep;
  merchantId: string | null;
  submitting: boolean;
  error: string | null;
}

export function useOnboarding() {
  const [state, setState] = useState<OnboardingState>({
    step: "info",
    merchantId: null,
    submitting: false,
    error: null,
  });

  const submitInfo = useCallback(
    async (payload: Omit<MerchantInfoForm, "id" | "status" | "created_at">) => {
      setState((s) => ({ ...s, submitting: true, error: null }));
      try {
        const form = await api.submitMerchantInfo(payload);
        setState((s) => ({ ...s, submitting: false, merchantId: form.merchant_id, step: "site" }));
      } catch (err) {
        setState((s) => ({ ...s, submitting: false, error: (err as Error).message }));
      }
    },
    []
  );

  const submitSite = useCallback(
    async (payload: Omit<SiteApplication, "id" | "status" | "created_at">) => {
      setState((s) => ({ ...s, submitting: true, error: null }));
      try {
        await api.submitSiteApplication(payload);
        setState((s) => ({ ...s, submitting: false, step: "products" }));
      } catch (err) {
        setState((s) => ({ ...s, submitting: false, error: (err as Error).message }));
      }
    },
    []
  );

  const submitProduct = useCallback(async (payload: Omit<Product, "id" | "created_at">) => {
    setState((s) => ({ ...s, submitting: true, error: null }));
    try {
      await api.submitProduct(payload);
      setState((s) => ({ ...s, submitting: false }));
    } catch (err) {
      setState((s) => ({ ...s, submitting: false, error: (err as Error).message }));
    }
  }, []);

  return { ...state, submitInfo, submitSite, submitProduct };
}
