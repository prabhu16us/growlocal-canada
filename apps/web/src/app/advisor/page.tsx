"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, getStoredToken, TenantInfo } from "@/lib/api";

interface RecommendationItem {
  id: string;
  category: string;
  provider_used: string;
  status: string;
  observation: string;
  supporting_data: Record<string, unknown>;
  business_impact: string;
  recommended_action: string;
  confidence_level: string;
  data_limitations: string;
}

export default function AdvisorPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, list] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<RecommendationItem[]>("/api/v1/advisor/recommendations"),
    ]);
    setTenant(t);
    setRecs(list);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleAnalyze = async () => {
    setBusy(true);
    try {
      await apiFetch("/api/v1/advisor/analyze", {
        method: "POST",
        body: JSON.stringify({}),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleStatus = async (id: string, status: "acknowledged" | "dismissed") => {
    setBusy(true);
    try {
      await apiFetch(`/api/v1/advisor/recommendations/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell tenantName={tenant?.name}>
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="flex flex-col justify-between gap-4 rounded-xl bg-white p-6 shadow-sm sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-brand-navy">AI Business Advisor</h1>
            <p className="mt-1 text-sm text-slate-600">
              Evidence-grounded recommendations with confidence &amp; data limitations
            </p>
          </div>
          <button
            onClick={handleAnalyze}
            disabled={busy}
            className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-navy disabled:opacity-50"
          >
            {busy ? "Analyzing..." : "Run Advisor Analysis"}
          </button>
        </header>

        <section className="space-y-4">
          {recs.map((rec) => (
            <div key={rec.id} className="rounded-xl bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-brand-navy px-2.5 py-0.5 text-xs font-semibold uppercase text-white">
                    {rec.category}
                  </span>
                  <span className="rounded bg-brand-teal/20 px-2.5 py-0.5 text-xs font-semibold capitalize text-brand-navy">
                    Confidence: {rec.confidence_level}
                  </span>
                  <span className="text-xs text-slate-500">
                    Provider: {rec.provider_used}
                  </span>
                </div>
                <span className="text-xs uppercase text-slate-500">{rec.status}</span>
              </div>

              <div className="mt-4 space-y-2 text-sm">
                <p>
                  <strong>Observation:</strong> {rec.observation}
                </p>
                <p>
                  <strong>Supporting Data:</strong>{" "}
                  <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
                    {JSON.stringify(rec.supporting_data)}
                  </code>
                </p>
                <p>
                  <strong>Business Impact:</strong> {rec.business_impact}
                </p>
                <p>
                  <strong>Recommended Action:</strong> {rec.recommended_action}
                </p>
                <p className="text-xs text-slate-500">
                  <strong>Data Limitations:</strong> {rec.data_limitations}
                </p>
              </div>

              {rec.status === "active" && (
                <div className="mt-4 flex gap-2">
                  <button
                    onClick={() => handleStatus(rec.id, "acknowledged")}
                    className="rounded-lg bg-brand-navy px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Acknowledge
                  </button>
                  <button
                    onClick={() => handleStatus(rec.id, "dismissed")}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
                  >
                    Dismiss
                  </button>
                </div>
              )}
            </div>
          ))}

          {recs.length === 0 && (
            <div className="rounded-xl bg-white p-6 text-sm text-slate-500 shadow-sm">
              No recommendations generated yet. Sync Visibility, Reputation, Leads, or Growth data first, then run Advisor Analysis.
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
