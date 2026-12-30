"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import {
  apiFetch,
  getStoredToken,
  LocationInfo,
  TenantInfo,
  UserSummary,
} from "@/lib/api";

export default function SettingsPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserSummary | null>(null);
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    Promise.all([
      apiFetch<UserSummary>("/api/v1/auth/me"),
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
    ])
      .then(([me, t, locs]) => {
        setUser(me);
        setTenant(t);
        setLocations(locs);
      })
      .catch(() => router.push("/login"));
  }, [router]);

  return (
    <AppShell tenantName={tenant?.name} userEmail={user?.email}>
      <div className="mx-auto max-w-4xl space-y-6">
        <h1 className="text-2xl font-bold text-brand-navy">
          Workspace Settings
        </h1>

        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-brand-navy">
            Tenant Details
          </h2>
          <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-slate-500">Workspace Name</dt>
              <dd className="font-medium">{tenant?.name ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Slug</dt>
              <dd className="font-mono text-xs">{tenant?.slug ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Data Residency</dt>
              <dd className="font-medium">
                {tenant?.data_residency_region ?? "ca-central-1"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Your Role</dt>
              <dd className="font-medium capitalize">
                {user?.role_name ?? "—"}
              </dd>
            </div>
          </dl>
        </div>

        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-brand-navy">Locations</h2>
          <ul className="mt-3 divide-y divide-slate-100 text-sm">
            {locations.map((loc) => (
              <li key={loc.id} className="flex justify-between py-2.5">
                <span className="font-medium">{loc.name}</span>
                <span className="text-slate-500">
                  {loc.city}, {loc.province} ({loc.country})
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </AppShell>
  );
}
