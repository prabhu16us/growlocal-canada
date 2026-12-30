"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, getStoredToken, LocationInfo, TenantInfo } from "@/lib/api";

interface IntegrationItem {
  id: string;
  provider: string;
  mode: string;
  status: string;
  sync_status: string;
}

const PROVIDERS = [
  { id: "gbp", name: "Google Business Profile", desc: "Profile insights & Google reviews (approval-dependent)" },
  { id: "gsc", name: "Google Search Console", desc: "Organic search clicks, impressions & queries" },
  { id: "ga4", name: "Google Analytics 4", desc: "Website traffic & conversion events" },
  { id: "local_rank_tracker", name: "Local Rank Tracker", desc: "Geo-grid & Maps ranking snapshots" },
  { id: "jobber", name: "Jobber (FSM)", desc: "Quotes, booked jobs & invoices via GraphQL (Primary MVP partner)" },
  { id: "housecall_pro", name: "Housecall Pro (FSM)", desc: "Requires customer MAX Plan for open API access" },
  { id: "servicetitan", name: "ServiceTitan (FSM)", desc: "Enterprise FSM (Marketplace Partner Program)" },
];

export default function IntegrationsPage() {
  const router = useRouter();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [integrations, setIntegrations] = useState<IntegrationItem[]>([]);
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    const [t, locs, ints] = await Promise.all([
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
      apiFetch<IntegrationItem[]>("/api/v1/integrations"),
    ]);
    setTenant(t);
    setLocations(locs);
    setIntegrations(ints);
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadData().catch(() => router.push("/login"));
  }, [router]);

  const handleConnectMock = async (provider: string) => {
    if (!locations[0]) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/integrations/connect-mock", {
        method: "POST",
        body: JSON.stringify({ location_id: locations[0].id, provider }),
      });
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell tenantName={tenant?.name}>
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="rounded-xl bg-white p-6 shadow-sm">
          <h1 className="text-2xl font-bold text-brand-navy">Integrations</h1>
          <p className="mt-1 text-sm text-slate-600">
            Mock adapters are explicitly labelled when live OAuth credentials are not configured.
          </p>
        </header>

        <div className="grid gap-4 sm:grid-cols-2">
          {PROVIDERS.map((p) => {
            const connected = integrations.find((i) => i.provider === p.id);
            return (
              <div key={p.id} className="rounded-xl bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-brand-navy">{p.name}</h2>
                  {connected && (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800">
                      {connected.mode.toUpperCase()} · {connected.status}
                    </span>
                  )}
                </div>
                <p className="mt-2 text-sm text-slate-600">{p.desc}</p>
                {!connected && (
                  <button
                    onClick={() => handleConnectMock(p.id)}
                    disabled={busy || !locations[0]}
                    className="mt-4 rounded-lg bg-brand-navy px-3 py-1.5 text-xs font-medium text-white hover:bg-brand-blue"
                  >
                    Connect Mock Adapter
                  </button>
                )}
              </div>
            );
          })}
        </div>

        {locations[0] && (
          <div className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold text-brand-navy">
              Live Website Lead Capture Endpoint
            </h2>
            <p className="mt-1 text-xs text-slate-600">
              POST website contact forms directly to this location endpoint:
            </p>
            <pre className="mt-3 overflow-x-auto rounded-lg bg-brand-navy p-3 text-xs text-brand-teal">
{`POST ${process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}/api/v1/public/enquiries/${locations[0].id}
Content-Type: application/json

{ "contact_name": "Jane Doe", "phone": "416-555-0123", "service_requested": "plumbing", "source_channel": "organic_seo" }`}
            </pre>
          </div>
        )}
      </div>
    </AppShell>
  );
}
