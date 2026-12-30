"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import {
  apiFetch,
  downloadAuthenticatedCsv,
  getStoredToken,
  TenantInfo,
} from "@/lib/api";

interface CustomerItem {
  id: string;
  full_name: string;
  city: string | null;
  total_jobs_count: number;
  measured_lifetime_revenue_cad: number;
  estimated_ltv_cad: number;
  segment: string;
  maintenance_opportunity: boolean;
  reactivation_candidate: boolean;
  is_mock: boolean;
}

interface RetentionSummary {
  total_customers: number;
  repeat_customers: number;
  repeat_rate_pct: number | null;
  maintenance_opportunities: number;
  reactivation_candidates: number;
  avg_estimated_ltv_cad: number | null;
  casl_notice: string;
}

export default function CustomersPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [customers, setCustomers] = useState<CustomerItem[]>([]);
  const [summary, setSummary] = useState<RetentionSummary | null>(null);

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<CustomerItem[]>("/api/v1/customers"),
      apiFetch<RetentionSummary>("/api/v1/customers/retention-summary"),
    ])
      .then(([t, custs, sum]) => {
        setTenant(t);
        setCustomers(custs);
        setSummary(sum);
      })
      .catch(() => router.push("/login"));
  }, [router]);

  return (
    <AppShell tenantName={tenant?.name}>
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="flex flex-col justify-between gap-4 rounded-xl bg-white p-6 shadow-sm sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-brand-navy">
              Customer Retention Intelligence
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Repeat-job analysis, segmentation, maintenance &amp; reactivation candidates, and estimated LTV
            </p>
          </div>
          <button
            onClick={() =>
              downloadAuthenticatedCsv(
                "/api/v1/customers/export.csv",
                "growlocal_customers.csv"
              )
            }
            className="rounded-lg border border-brand-navy px-4 py-2 text-sm font-semibold text-brand-navy"
          >
            Export CSV
          </button>
        </header>

        {summary?.casl_notice && (
          <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs font-medium text-brand-navy">
            {summary.casl_notice}
          </div>
        )}

        <section className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Total Customers</span>
            <p className="mt-1 text-2xl font-bold">{summary?.total_customers ?? 0}</p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Repeat Rate</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.repeat_rate_pct != null ? `${summary.repeat_rate_pct}%` : "—"}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Reactivation Candidates</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.reactivation_candidates ?? 0}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Avg Estimated LTV (CAD)</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.avg_estimated_ltv_cad != null
                ? `$${summary.avg_estimated_ltv_cad.toLocaleString()}`
                : "—"}
            </p>
          </div>
        </section>

        <section className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold">Customer Segments</h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Customer</th>
                  <th className="py-2">Segment</th>
                  <th className="py-2">Jobs</th>
                  <th className="py-2">Measured Revenue</th>
                  <th className="py-2">Estimated LTV</th>
                  <th className="py-2">Flags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {customers.map((c) => (
                  <tr key={c.id}>
                    <td className="py-2.5 font-medium">
                      {c.full_name}
                      {c.is_mock && (
                        <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                          Mock
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 capitalize">{c.segment.replace("_", " ")}</td>
                    <td className="py-2.5">{c.total_jobs_count}</td>
                    <td className="py-2.5">${c.measured_lifetime_revenue_cad.toLocaleString()}</td>
                    <td className="py-2.5 text-slate-600">
                      ${c.estimated_ltv_cad.toLocaleString()}
                    </td>
                    <td className="py-2.5 text-xs">
                      {c.reactivation_candidate && (
                        <span className="rounded bg-brand-teal/20 px-2 py-0.5 font-medium">
                          Reactivate
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
                {customers.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-4 text-center text-slate-500">
                      Sync FSM data on Business Growth to populate customer retention profiles.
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
