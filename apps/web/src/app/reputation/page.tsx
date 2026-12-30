"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, getStoredToken, LocationInfo, TenantInfo } from "@/lib/api";

interface ReviewItem {
  id: string;
  reviewer_name: string;
  rating: number;
  comment: string | null;
  sentiment: string;
  is_negative_alert: boolean;
  is_mock: boolean;
  reply_status: string;
  draft_reply: string | null;
  published_reply: string | null;
}

interface ReputationSummary {
  total_reviews: number;
  average_rating: number | null;
  negative_alerts: number;
  pending_approval_count: number;
  published_replies_count: number;
  contains_mock_data: boolean;
}

export default function ReputationPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [summary, setSummary] = useState<ReputationSummary | null>(null);
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, locs, revs, sum] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
      apiFetch<ReviewItem[]>("/api/v1/reputation/reviews"),
      apiFetch<ReputationSummary>("/api/v1/reputation/summary"),
    ]);
    setTenant(t);
    setLocations(locs);
    setReviews(revs);
    setSummary(sum);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleSync = async () => {
    if (!locations[0]) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/reputation/sync", {
        method: "POST",
        body: JSON.stringify({ location_id: locations[0].id }),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleReplyAction = async (reviewId: string, action: "draft-reply" | "approve-reply" | "publish-reply") => {
    setBusy(true);
    try {
      await apiFetch(`/api/v1/reputation/reviews/${reviewId}/${action}`, {
        method: "POST",
        body: action === "draft-reply" ? JSON.stringify({}) : undefined,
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
              Reputation Intelligence
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Google review monitoring &amp; approval-gated response workflow
            </p>
          </div>
          <button
            onClick={handleSync}
            disabled={busy || !locations[0]}
            className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-navy disabled:opacity-50"
          >
            {busy ? "Syncing..." : "Sync Mock Google Reviews"}
          </button>
        </header>

        <section className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Total Reviews</span>
            <p className="mt-1 text-2xl font-bold">{summary?.total_reviews ?? 0}</p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Avg Rating</span>
            <p className="mt-1 text-2xl font-bold">{summary?.average_rating ?? "—"}</p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Negative Alerts</span>
            <p className="mt-1 text-2xl font-bold text-red-600">
              {summary?.negative_alerts ?? 0}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Pending Approval</span>
            <p className="mt-1 text-2xl font-bold">{summary?.pending_approval_count ?? 0}</p>
          </div>
        </section>

        <section className="space-y-4">
          {reviews.map((rev) => (
            <div key={rev.id} className="rounded-xl bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <span className="font-semibold">{rev.reviewer_name}</span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium">
                    {rev.rating} ★ ({rev.sentiment})
                  </span>
                  {rev.is_negative_alert && (
                    <span className="rounded bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-700">
                      Negative Alert
                    </span>
                  )}
                  {rev.is_mock && (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                      Mock Data
                    </span>
                  )}
                </div>
                <span className="text-xs uppercase tracking-wide text-slate-500">
                  Reply: {rev.reply_status}
                </span>
              </div>

              <p className="mt-2 text-sm text-slate-700">{rev.comment}</p>

              {(rev.draft_reply || rev.published_reply) && (
                <div className="mt-3 rounded-lg bg-brand-bg p-3 text-sm text-brand-navy">
                  <span className="font-semibold">
                    {rev.reply_status === "published" ? "Published Reply: " : "Draft Reply: "}
                  </span>
                  {rev.published_reply || rev.draft_reply}
                </div>
              )}

              <div className="mt-4 flex flex-wrap gap-2">
                {rev.reply_status === "none" && (
                  <button
                    onClick={() => handleReplyAction(rev.id, "draft-reply")}
                    className="rounded-lg bg-brand-navy px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Generate AI Draft Reply
                  </button>
                )}
                {rev.reply_status === "draft" && (
                  <button
                    onClick={() => handleReplyAction(rev.id, "approve-reply")}
                    className="rounded-lg bg-brand-blue px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Approve Reply
                  </button>
                )}
                {rev.reply_status === "approved" && (
                  <button
                    onClick={() => handleReplyAction(rev.id, "publish-reply")}
                    className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Publish Approved Reply
                  </button>
                )}
              </div>
            </div>
          ))}
        </section>
      </div>
    </AppShell>
  );
}
