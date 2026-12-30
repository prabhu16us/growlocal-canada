"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, getStoredToken, LocationInfo, TenantInfo } from "@/lib/api";

interface KeywordItem {
  id: string;
  keyword: string;
  service_category: string;
  target_city: string;
}

interface SnapshotItem {
  id: string;
  source_system: string;
  data_origin: string;
  is_mock: boolean;
  maps_rank: number | null;
  organic_rank: number | null;
  gbp_views: number | null;
  gbp_actions: number | null;
  seo_health_score: number | null;
  geo_grid_json: Array<{ row: number; col: number; rank: number; label: string }>;
  competitor_json: Array<{ name: string; avg_rating: number; reviews: number; maps_rank: number }>;
}

export default function VisibilityPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [keywords, setKeywords] = useState<KeywordItem[]>([]);
  const [snapshots, setSnapshots] = useState<SnapshotItem[]>([]);
  const [newKeyword, setNewKeyword] = useState("");
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, locs, kws, snaps] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
      apiFetch<KeywordItem[]>("/api/v1/visibility/keywords"),
      apiFetch<SnapshotItem[]>("/api/v1/visibility/snapshots"),
    ]);
    setTenant(t);
    setLocations(locs);
    setKeywords(kws);
    setSnapshots(snaps);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleAddKeyword = async (e: FormEvent) => {
    e.preventDefault();
    if (!locations[0] || !newKeyword.trim()) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/visibility/keywords", {
        method: "POST",
        body: JSON.stringify({
          location_id: locations[0].id,
          keyword: newKeyword.trim(),
          service_category: "plumbing",
          target_city: locations[0].city,
        }),
      });
      setNewKeyword("");
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleSync = async () => {
    if (!locations[0]) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/visibility/sync", {
        method: "POST",
        body: JSON.stringify({ location_id: locations[0].id }),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const gbpSnap = snapshots.find((s) => s.gbp_views !== null);
  const gridSnap = snapshots.find((s) => s.geo_grid_json.length > 0);

  return (
    <AppShell tenantName={tenant?.name}>
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="flex flex-col justify-between gap-4 rounded-xl bg-white p-6 shadow-sm sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-brand-navy">
              Local Visibility Intelligence
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Google Business Profile metrics, local keywords &amp; geo-grid rankings
            </p>
          </div>
          <button
            onClick={handleSync}
            disabled={busy || !locations[0]}
            className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-navy disabled:opacity-50"
          >
            {busy ? "Syncing..." : "Run Mock Visibility Sync"}
          </button>
        </header>

        <section className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase text-slate-500">GBP Views</span>
              <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                {gbpSnap?.is_mock ? "Mock · Estimated" : "Measured"}
              </span>
            </div>
            <p className="mt-2 text-2xl font-bold">{gbpSnap?.gbp_views ?? "—"}</p>
          </div>

          <div className="rounded-xl bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase text-slate-500">GBP Actions</span>
              <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                {gbpSnap?.is_mock ? "Mock · Estimated" : "Measured"}
              </span>
            </div>
            <p className="mt-2 text-2xl font-bold">{gbpSnap?.gbp_actions ?? "—"}</p>
          </div>

          <div className="rounded-xl bg-white p-5 shadow-sm">
            <span className="text-xs font-medium uppercase text-slate-500">SEO Health</span>
            <p className="mt-2 text-2xl font-bold">
              {gbpSnap?.seo_health_score ? `${gbpSnap.seo_health_score}%` : "—"}
            </p>
          </div>
        </section>

        <section className="grid gap-6 md:grid-cols-2">
          <div className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold">Tracked Local Keywords</h2>
            <form onSubmit={handleAddKeyword} className="mt-3 flex gap-2">
              <input
                type="text"
                value={newKeyword}
                onChange={(e) => setNewKeyword(e.target.value)}
                placeholder="e.g. emergency plumber toronto"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                disabled={busy}
                className="rounded-lg bg-brand-navy px-4 py-2 text-sm font-medium text-white"
              >
                Add
              </button>
            </form>
            <ul className="mt-4 divide-y divide-slate-100 text-sm">
              {keywords.map((kw) => (
                <li key={kw.id} className="flex justify-between py-2">
                  <span className="font-medium">{kw.keyword}</span>
                  <span className="text-slate-500">{kw.target_city}</span>
                </li>
              ))}
              {keywords.length === 0 && (
                <li className="py-3 text-slate-500">No keywords tracked yet.</li>
              )}
            </ul>
          </div>

          <div className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold">Geo-Grid Rank Heatmap</h2>
            {gridSnap ? (
              <div className="mt-4 grid grid-cols-3 gap-2">
                {gridSnap.geo_grid_json.map((cell, idx) => (
                  <div
                    key={idx}
                    className={`rounded-lg p-3 text-center text-xs font-semibold ${
                      cell.rank <= 3
                        ? "bg-brand-teal/30 text-brand-navy"
                        : "bg-amber-100 text-amber-900"
                    }`}
                  >
                    <div>#{cell.rank}</div>
                    <div className="mt-0.5 font-normal text-slate-600">{cell.label}</div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-4 text-sm text-slate-500">
                Add a keyword and run sync to generate a geo-grid snapshot.
              </p>
            )}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
