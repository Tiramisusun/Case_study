import { FormEvent, useState } from "react";
import { useOnboarding } from "../viewmodels/useOnboarding";

export default function OnboardingWizard() {
  const { step, merchantId, submitting, error, submitInfo, submitSite, submitProduct } =
    useOnboarding();

  return (
    <div className="page">
      <h1>商户入驻</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {step === "info" && <InfoStep submitting={submitting} onSubmit={submitInfo} />}
      {step === "site" && merchantId && (
        <SiteStep merchantId={merchantId} submitting={submitting} onSubmit={submitSite} />
      )}
      {step === "products" && merchantId && (
        <ProductStep merchantId={merchantId} submitting={submitting} onSubmit={submitProduct} />
      )}
    </div>
  );
}

function InfoStep({
  submitting,
  onSubmit,
}: {
  submitting: boolean;
  onSubmit: (payload: { merchant_id: string; business_name: string; license_no: string; contact: string }) => void;
}) {
  const [businessName, setBusinessName] = useState("");
  const [licenseNo, setLicenseNo] = useState("");
  const [contact, setContact] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit({ merchant_id: "", business_name: businessName, license_no: licenseNo, contact });
  };

  return (
    <form onSubmit={handleSubmit}>
      <h2>Step 1 · 商户信息</h2>
      <label>
        Business name
        <input value={businessName} onChange={(e) => setBusinessName(e.target.value)} required />
      </label>
      <label>
        License no
        <input value={licenseNo} onChange={(e) => setLicenseNo(e.target.value)} required />
      </label>
      <label>
        Contact
        <input value={contact} onChange={(e) => setContact(e.target.value)} required />
      </label>
      <button type="submit" disabled={submitting}>
        Next
      </button>
    </form>
  );
}

function SiteStep({
  merchantId,
  submitting,
  onSubmit,
}: {
  merchantId: string;
  submitting: boolean;
  onSubmit: (payload: { merchant_id: string; lat: number; lng: number; address: string }) => void;
}) {
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [address, setAddress] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit({ merchant_id: merchantId, lat: parseFloat(lat), lng: parseFloat(lng), address });
  };

  return (
    <form onSubmit={handleSubmit}>
      <h2>Step 2 · 商户房源</h2>
      <label>
        Lat
        <input value={lat} onChange={(e) => setLat(e.target.value)} required />
      </label>
      <label>
        Lng
        <input value={lng} onChange={(e) => setLng(e.target.value)} required />
      </label>
      <label>
        Address
        <input value={address} onChange={(e) => setAddress(e.target.value)} required />
      </label>
      <button type="submit" disabled={submitting}>
        Next
      </button>
    </form>
  );
}

function ProductStep({
  merchantId,
  submitting,
  onSubmit,
}: {
  merchantId: string;
  submitting: boolean;
  onSubmit: (payload: { merchant_id: string; name: string; category: string; price: number }) => void;
}) {
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [price, setPrice] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit({ merchant_id: merchantId, name, category, price: parseFloat(price) });
    setName("");
    setCategory("");
    setPrice("");
  };

  return (
    <form onSubmit={handleSubmit}>
      <h2>Step 3 · 商户商品</h2>
      <label>
        Name
        <input value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      <label>
        Category
        <input value={category} onChange={(e) => setCategory(e.target.value)} required />
      </label>
      <label>
        Price
        <input value={price} onChange={(e) => setPrice(e.target.value)} required />
      </label>
      <button type="submit" disabled={submitting}>
        Add product
      </button>
    </form>
  );
}
