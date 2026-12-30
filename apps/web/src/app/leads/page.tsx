"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import {
  apiFetch,
  downloadAuthenticatedCsv,
  getStoredToken,
  LocationInfo,
  TenantInfo,
} from "@/lib/api";

interface LeadItem {
  id: string;
  contact_name: string;
  phone_normalized: string | null;
  email_normalized: string | null;
  service_requested: string;
  lead_type: string;
  source_channel: string;
  data_origin: string;
  is_mock: boolean;
  is_missed_call: boolean;
  quality: string;
  stage: string;
  response_time_minutes: number | null;
}

interface ChannelPerformance {
  channel: string;
  lead_count: number;
  qualified_count: number;
  booked_count: number;
  monthly_spend_cad: number;
  cost_per_lead_cad: number | null;
  spend_data_origin: string;
}

interface LeadSummary {
  total_leads: number;
  qualified_leads: number;
  missed_calls: number;
  booked_leads: number;
  avg_response_time_minutes: number | null;
  overall_cost_per_lead_cad: number | null;
  conversion_rate_pct: number | null;
  contains_mock_data: boolean;
  by_channel: ChannelPerformance[];
}

export default function LeadsPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [leads, setLeads] = useState<LeadItem[]>([]);
  const [summary, setSummary] = useState<LeadSummary | null>(null);
  const [contactName, setContactName] = useState("");
  const [phone, setPhone] = useState("");
  const [channel, setChannel] = useState("organic_seo");
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, locs, list, sum] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
      apiFetch<LeadItem[]>("/api/v1/leads"),
      apiFetch<LeadSummary>("/api/v1/leads/summary"),
    ]);
    setTenant(t);
    setLocations(locs);
    setLeads(list);
    setSummary(sum);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleAddLead = async (e: FormEvent) => {
    e.preventDefault();
    if (!locations[0] || !contactName.trim()) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/leads", {
        method: "POST",
        body: JSON.stringify({
          location_id: locations[0].id,
          contact_name: contactName.trim(),
          phone: phone.trim() || null,
          source_channel: channel,
          lead_type: "web_form",
          data_origin: "measured",
        }),
      });
      setContactName("");
      setPhone("");
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleSyncCalls = async () => {
    if (!locations[0]) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/leads/sync-mock-calls", {
        method: "POST",
        body: JSON.stringify({ location_id: locations[0].id }),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateStage = async (leadId: string, stage: string) => {
    setBusy(true);
    try {
      await apiFetch(`/api/v1/leads/${leadId}`, {
        method: "PATCH",
        body: JSON.stringify({ stage, mark_responded_now: true }),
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
            <h1 className="text-2xl font-bold text-brand-navy">Lead Intelligence</h1>
            <p className="mt-1 text-sm text-slate-600">
              Enquiry tracking, missed-call alerts, CPL &amp; response-time analytics
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() =>
                downloadAuthenticatedCsv("/api/v1/leads/export.csv", "growlocal_leads.csv")
              }
              className="rounded-lg border border-brand-navy px-4 py-2 text-sm font-semibold text-brand-navy"
            >
              Export CSV
            </button>
            <button
              onClick={handleSyncCalls}
              disabled={busy || !locations[0]}
              className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-navy disabled:opacity-50"
            >
              {busy ? "Syncing..." : "Sync Mock Call Tracking"}
            </button>
          </div>
        </header>

        <section className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Total Enquiries</span>
            <p className="mt-1 text-2xl font-bold">{summary?.total_leads ?? 0}</p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Missed Calls</span>
            <p className="mt-1 text-2xl font-bold text-red-600">
              {summary?.missed_calls ?? 0}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Avg Response (min)</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.avg_response_time_minutes ?? "—"}
            </p>
          </div>
          <div className="rounded-xl bg-white p-4 shadow-sm">
            <span className="text-xs text-slate-500">Overall CPL (CAD)</span>
            <p className="mt-1 text-2xl font-bold">
              {summary?.overall_cost_per_lead_cad != null
                ? `$${summary.overall_cost_per_lead_cad}`
                : "—"}
            </p>
          </div>
        </section>

        <section className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold">Log Website Enquiry</h2>
          <form onSubmit={handleAddLead} className="mt-3 grid gap-3 sm:grid-cols-4">
            <input
              type="text"
              required
              value={contactName}
              onChange={(e) => setContactName(e.target.value)}
              placeholder="Customer name"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="Phone (e.g. 416-555-0101)"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="organic_seo">Organic SEO</option>
              <option value="google_ads">Google Ads</option>
              <option value="gbp">Google Business Profile</option>
              <option value="referral">Referral</option>
            </select>
            <button
              type="submit"
              disabled={busy}
              className="rounded-lg bg-brand-navy px-4 py-2 text-sm font-medium text-white"
            >
              Add Enquiry
            </button>
          </form>
        </section>

        <section className="space-y-3">
          {leads.map((lead) => (
            <div
              key={lead.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white p-4 shadow-sm"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold">{lead.contact_name}</span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs">
                    {lead.source_channel} · {lead.lead_type}
                  </span>
                  <span className="rounded bg-brand-teal/20 px-2 py-0.5 text-[10px] font-semibold">
                    {lead.data_origin}
                  </span>
                  {lead.is_mock && (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                      Mock Data
                    </span>
                  )}
                  {lead.is_missed_call && (
                    <span className="rounded bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-700">
                      Missed Call
                    </span>
                  )}
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {lead.phone_normalized || lead.email_normalized || "No contact info"} · Stage:{" "}
                  <strong className="capitalize">{lead.stage}</strong> · Response:{" "}
                  {lead.response_time_minutes != null
                    ? `${lead.response_time_minutes} min`
                    : "Pending"}
                </p>
              </div>
              {lead.stage !== "booked" && (
                <button
                  onClick={() => handleUpdateStage(lead.id, "booked")}
                  className="rounded-lg bg-brand-blue px-3 py-1.5 text-xs font-medium text-white"
                >
                  Mark Booked
                </button>
              )}
            </div>
          ))}
        </section>
      </div>
    </AppShell>
  );
}
