"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import {
  apiFetch,
  getStoredToken,
  LocationInfo,
  TenantInfo,
  UserSummary,
} from "@/lib/api";

export default function OverviewPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserSummary | null>(null);
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [locations, setLocations] = useState<LocationInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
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
      .catch((err: Error) => {
        setError(err.message);
      });
  }, [router]);

  return (
    <AppShell tenantName={tenant?.name} userEmail={user?.email}>
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="flex flex-col justify-between gap-4 rounded-xl bg-white p-6 shadow-sm sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-brand-navy">
              Workspace Overview
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Phase 1 Multi-Tenant SaaS Foundation · Canadian Data Residency (
              {tenant?.data_residency_region || "ca-central-1"})
            </p>
          </div>
          <Link
            href="/settings"
            className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-medium text-white hover:bg-brand-navy"
          >
            Manage Workspace
          </Link>
        </header>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        <section className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl bg-white p-5 shadow-sm">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Active Workspace
            </p>
            <p className="mt-2 text-xl font-semibold text-brand-navy">
              {tenant?.name ?? "Loading..."}
            </p>
            <span className="mt-2 inline-block rounded-full bg-brand-teal/20 px-2.5 py-0.5 text-xs font-medium text-brand-navy">
              Plan: {tenant?.plan_tier ?? "—"}
            </span>
          </div>

          <div className="rounded-xl bg-white p-5 shadow-sm">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Your Role
            </p>
            <p className="mt-2 text-xl font-semibold capitalize text-brand-navy">
              {user?.role_name ?? "—"}
            </p>
            <p className="mt-1 text-xs text-slate-500">{user?.email}</p>
          </div>

          <div className="rounded-xl bg-white p-5 shadow-sm">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Canadian Locations
            </p>
            <p className="mt-2 text-xl font-semibold text-brand-navy">
              {locations.length}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {locations[0]
                ? `${locations[0].city}, ${locations[0].province}`
                : "No locations yet"}
            </p>
          </div>
        </section>

        <section className="rounded-xl border border-dashed border-slate-300 bg-white p-6">
          <h2 className="text-base font-semibold text-brand-navy">
            Upcoming Modules (Phases 2–6)
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Local Visibility, Reputation, Lead Intelligence, FSM Revenue Sync
            (Jobber), and the AI Business Advisor will unlock in subsequent
            approved phases.
          </p>
        </section>
      </div>
    </AppShell>
  );
}
