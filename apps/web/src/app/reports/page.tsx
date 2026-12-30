"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, getStoredToken, TenantInfo } from "@/lib/api";

interface PlanOption {
  plan_code: string;
  name: string;
  monthly_price_cad: number;
  features: string[];
}

interface SubscriptionInfo {
  plan_code: string;
  monthly_price_cad: number;
  status: string;
  live_billing_enabled: boolean;
}

export default function ReportsAndPlansPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [plans, setPlans] = useState<PlanOption[]>([]);
  const [sub, setSub] = useState<SubscriptionInfo | null>(null);
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, p, s] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<PlanOption[]>("/api/v1/billing/plans"),
      apiFetch<SubscriptionInfo>("/api/v1/billing/subscription"),
    ]);
    setTenant(t);
    setPlans(p);
    setSub(s);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleSelectPlan = async (planCode: string) => {
    setBusy(true);
    try {
      await apiFetch("/api/v1/billing/select-plan", {
        method: "POST",
        body: JSON.stringify({ plan_code: planCode }),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell tenantName={tenant?.name}>
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="rounded-xl bg-white p-6 shadow-sm">
          <h1 className="text-2xl font-bold text-brand-navy">
            Reports &amp; Subscription Plans (CAD)
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Pricing hypotheses for Canadian contractors · Live payment processing is disabled
          </p>
        </header>

        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs font-medium text-brand-navy">
          Current Plan: <strong className="uppercase">{sub?.plan_code ?? "—"}</strong> ($
          {sub?.monthly_price_cad ?? 0} CAD/mo · {sub?.status ?? "trialing"} · Live Billing:{" "}
          {sub?.live_billing_enabled ? "Enabled" : "Disabled"})
        </div>

        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {plans.map((p) => {
            const isCurrent = sub?.plan_code === p.plan_code;
            return (
              <div
                key={p.plan_code}
                className={`flex flex-col justify-between rounded-xl bg-white p-5 shadow-sm ${
                  isCurrent ? "ring-2 ring-brand-blue" : ""
                }`}
              >
                <div>
                  <h2 className="font-bold text-brand-navy">{p.name}</h2>
                  <p className="mt-2 text-2xl font-bold text-brand-blue">
                    ${p.monthly_price_cad} <span className="text-xs font-normal">CAD/mo</span>
                  </p>
                  <ul className="mt-3 space-y-1 text-xs text-slate-600">
                    {p.features.map((f) => (
                      <li key={f}>• {f}</li>
                    ))}
                  </ul>
                </div>
                <button
                  onClick={() => handleSelectPlan(p.plan_code)}
                  disabled={busy || isCurrent}
                  className="mt-4 w-full rounded-lg bg-brand-navy py-2 text-xs font-semibold text-white disabled:opacity-50"
                >
                  {isCurrent ? "Selected Plan" : "Select Plan (No Charge)"}
                </button>
              </div>
            );
          })}
        </section>
      </div>
    </AppShell>
  );
}
