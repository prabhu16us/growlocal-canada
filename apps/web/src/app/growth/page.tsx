"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, getStoredToken, LocationInfo, TenantInfo } from "@/lib/api";

interface ChannelRevenue {
  channel: string;
  estimates_count: number;
  accepted_estimates_count: number;
  booked_jobs_count: number;
  completed_jobs_count: number;
  attributed_revenue_cad: number;
  spend_cad: number;
  roi_multiple: number | null;
}

interface GrowthSummary {
  total_estimates: number;
  accepted_estimates: number;
  estimate_acceptance_rate_pct: number | null;
  lost_opportunities_count: number;
  lost_opportunities_value_cad: number;
  booked_jobs: number;
  completed_jobs: number;
  repeat_customers: number;
  total_attributed_revenue_cad: number;
  contains_mock_data: boolean;
  by_channel: ChannelRevenue[];
}

export default function GrowthPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [summary, setSummary] = useState<GrowthSummary | null>(null);
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, locs, sum] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
      apiFetch<GrowthSummary>("/api/v1/growth/summary"),
    ]);
    setTenant(t);
    setLocations(locs);
    setSummary(sum);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleSyncJobber = async () => {
    if (!locations[0]) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/growth/sync-mock-jobber", {
        method: "POST",
        body: JSON.stringify({ location_id: locations[0].id }),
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
            <h1 className="text-2xl font-bold text-brand-navy">
              Business Growth &amp; FSM Revenue
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Estimates, booked/completed jobs, repeat customers &amp; channel ROI
            </p>
          </div>
          <button
            onClick={handleSyncJobber}
            disabled={busy || !locations[0]}
            className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-navy disabled:opacity-50"
          >
            {busy ? "Syncing..." : "Sync Mock Jobber Data"}
          </button>
        </header>

        {summary?.contains_mock_data && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-800">
            Mock FSM Data Active: Records shown below are from MockJobberAdapter for validation/testing.
          </div>
        )}

        <section className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Attributed Revenue (CAD)</span>
            <p className="mt-1 text-2xl font-bold">
              ${summary?.total_attributed_revenue_cad.toLocaleString() ?? "0"}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Estimate Acceptance</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.estimate_acceptance_rate_pct != null
                ? `${summary.estimate_acceptance_rate_pct}%`
                : "—"}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Completed Jobs</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.completed_jobs ?? 0} / {summary?.booked_jobs ?? 0}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Lost Opportunities</span>
            <p className="mt-1 text-2xl font-bold text-red-600">
              ${summary?.lost_opportunities_value_cad.toLocaleString() ?? "0"}
            </p>
          </div>
        </section>

        <section className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold">Revenue by Marketing Channel</h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Channel</th>
                  <th className="py-2">Estimates</th>
                  <th className="py-2">Accepted</th>
                  <th className="py-2">Completed Jobs</th>
                  <th className="py-2">Revenue (CAD)</th>
                  <th className="py-2">ROI</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(summary?.by_channel ?? []).map((ch) => (
                  <tr key={ch.channel}>
                    <td className="py-2.5 font-medium">{ch.channel}</td>
                    <td className="py-2.5">{ch.estimates_count}</td>
                    <td className="py-2.5">{ch.accepted_estimates_count}</td>
                    <td className="py-2.5">{ch.completed_jobs_count}</td>
                    <td className="py-2.5 font-semibold">
                      ${ch.attributed_revenue_cad.toLocaleString()}
                    </td>
                    <td className="py-2.5">
                      {ch.roi_multiple != null ? `${ch.roi_multiple}x` : "—"}
                    </td>
                  </tr>
                ))}
                {(summary?.by_channel ?? []).length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-4 text-center text-slate-500">
                      Run Mock Jobber sync to see channel attribution.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
