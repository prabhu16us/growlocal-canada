"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PublicLanding } from "@/components/PublicLanding";
import {
  apiFetch,
  clearStoredTokens,
  getStoredToken,
  LocationInfo,
  TenantInfo,
  UserSummary,
} from "@/lib/api";

interface LabeledMetric {
  value: number | string | null;
  origin: "actual" | "estimated" | "unavailable";
}

interface DashboardData {
  total_enquiries: LabeledMetric;
  qualified_leads: LabeledMetric;
  missed_calls: LabeledMetric;
  booked_jobs: LabeledMetric;
  completed_jobs: LabeledMetric;
  conversion_rate_pct: LabeledMetric;
  attributed_revenue_cad: LabeledMetric;
  local_visibility_maps_rank: LabeledMetric;
  average_review_rating: LabeledMetric;
  total_reviews: LabeledMetric;
  repeat_customer_rate_pct: LabeledMetric;
  active_ai_recommendations: LabeledMetric;
  contains_mock_data: boolean;
  channel_performance: Array<{
    channel: string;
    leads: number;
    booked_jobs: number;
    revenue_cad: number;
  }>;
}

function OriginBadge({ origin }: { origin: LabeledMetric["origin"] }) {
  const styles =
    origin === "actual"
      ? "bg-emerald-100 text-emerald-800"
      : origin === "estimated"
      ? "bg-amber-100 text-amber-800"
      : "bg-slate-100 text-slate-600";
  return (
    <span className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${styles}`}>
      {origin}
    </span>
  );
}

export default function ExecutiveDashboardPage() {
  const [authChecked, setAuthChecked] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState<UserSummary | null>(null);
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [data, setData] = useState<DashboardData | null>(null);
  const [locationFilter, setLocationFilter] = useState("");
  const [channelFilter, setChannelFilter] = useState("");

  const loadDashboard = async (locId: string, ch: string) => {
    const params = new URLSearchParams();
    if (locId) params.set("location_id", locId);
    if (ch) params.set("channel", ch);
    const qs = params.toString() ? `?${params.toString()}` : "";
    const dash = await apiFetch<DashboardData>(`/api/v1/dashboard/overview${qs}`);
    setData(dash);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      setIsAuthenticated(false);
      setAuthChecked(true);
      return;
    }
    Promise.all([
      apiFetch<UserSummary>("/api/v1/auth/me"),
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
    ])
      .then(async ([me, t, locs]) => {
        setUser(me);
        setTenant(t);
        setLocations(locs);
        setIsAuthenticated(true);
        await loadDashboard("", "");
      })
      .catch(() => {
        clearStoredTokens();
        setIsAuthenticated(false);
      })
      .finally(() => setAuthChecked(true));
  }, []);

  if (!authChecked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-bg text-sm text-slate-600">
        Loading GrowLocal Canada...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <PublicLanding />;
  }

  const handleFilterChange = (locId: string, ch: string) => {
    setLocationFilter(locId);
    setChannelFilter(ch);
    loadDashboard(locId, ch);
  };

  const kpis = data
    ? [
        { label: "Total Enquiries", metric: data.total_enquiries },
        { label: "Qualified Leads", metric: data.qualified_leads },
        { label: "Missed Calls", metric: data.missed_calls },
        { label: "Booked Jobs", metric: data.booked_jobs },
        { label: "Completed Jobs", metric: data.completed_jobs },
        { label: "Conversion Rate (%)", metric: data.conversion_rate_pct },
        { label: "Attributed Revenue (CAD)", metric: data.attributed_revenue_cad, prefix: "$" },
        { label: "Avg Maps Rank", metric: data.local_visibility_maps_rank, prefix: "#" },
        { label: "Avg Review Rating", metric: data.average_review_rating },
        { label: "Total Reviews", metric: data.total_reviews },
        { label: "Repeat Customer Rate (%)", metric: data.repeat_customer_rate_pct },
        { label: "AI Recommendations", metric: data.active_ai_recommendations },
      ]
    : [];

  return (
    <AppShell tenantName={tenant?.name} userEmail={user?.email}>
      <div className="mx-auto max-w-6xl space-y-6">
        <header className="flex flex-col justify-between gap-4 rounded-xl bg-white p-6 shadow-sm md:flex-row md:items-center">
          <div>
            <h1 className="text-2xl font-bold text-brand-navy">
              Executive Growth Dashboard
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {tenant?.name ?? "Workspace"} · Canadian Data Residency (
              {tenant?.data_residency_region ?? "ca-central-1"})
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <select
              value={locationFilter}
              onChange={(e) => handleFilterChange(e.target.value, channelFilter)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            >
              <option value="">All Locations</option>
              {locations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.city}, {loc.province}
                </option>
              ))}
            </select>

            <select
              value={channelFilter}
              onChange={(e) => handleFilterChange(locationFilter, e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            >
              <option value="">All Channels</option>
              <option value="google_ads">Google Ads</option>
              <option value="organic_seo">Organic SEO</option>
              <option value="gbp">Google Business Profile</option>
              <option value="referral">Referral</option>
            </select>
          </div>
        </header>

        {data?.contains_mock_data && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-800">
            Demo / Mock Adapter Data Included: Some metrics reflect mock integrations for validation.
          </div>
        )}

        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {kpis.map((item) => (
            <div key={item.label} className="rounded-xl bg-white p-4 shadow-sm">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-slate-500">{item.label}</span>
                <OriginBadge origin={item.metric.origin} />
              </div>
              <p className="mt-2 text-2xl font-bold text-brand-navy">
                {item.metric.value !== null && item.metric.value !== undefined
                  ? `${item.prefix ?? ""}${item.metric.value}`
                  : "—"}
              </p>
            </div>
          ))}
        </section>

        <section className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold">Marketing Channel Performance</h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Channel</th>
                  <th className="py-2">Enquiries</th>
                  <th className="py-2">Booked Jobs</th>
                  <th className="py-2">Attributed Revenue (CAD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.channel_performance ?? []).map((ch) => (
                  <tr key={ch.channel}>
                    <td className="py-2.5 font-medium">{ch.channel}</td>
                    <td className="py-2.5">{ch.leads}</td>
                    <td className="py-2.5">{ch.booked_jobs}</td>
                    <td className="py-2.5 font-semibold">
                      ${ch.revenue_cad.toLocaleString()}
                    </td>
                  </tr>
                ))}
                {(data?.channel_performance ?? []).length === 0 && (
                  <tr>
                    <td colSpan={4} className="py-4 text-center text-slate-500">
                      No channel data recorded yet.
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
