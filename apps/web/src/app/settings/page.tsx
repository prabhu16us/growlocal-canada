"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import {
  apiFetch,
  clearStoredTokens,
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
  const [team, setTeam] = useState<UserSummary[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteName, setInviteName] = useState("");
  const [invitePassword, setInvitePassword] = useState("");
  const [inviteRole, setInviteRole] = useState("viewer");
  const [currentPw, setCurrentPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  const loadAll = async () => {
    const [me, t, locs] = await Promise.all([
      apiFetch<UserSummary>("/api/v1/auth/me"),
      apiFetch<TenantInfo>("/api/v1/tenants/current"),
      apiFetch<LocationInfo[]>("/api/v1/locations"),
    ]);
    setUser(me);
    setTenant(t);
    setLocations(locs);
    if (me.role_name === "owner" || me.role_name === "manager") {
      const users = await apiFetch<UserSummary[]>("/api/v1/users");
      setTeam(users);
    }
  };

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/login");
      return;
    }
    loadAll().catch(() => router.push("/login"));
  }, [router]);

  const handleInvite = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    await apiFetch("/api/v1/users", {
      method: "POST",
      body: JSON.stringify({
        email: inviteEmail,
        full_name: inviteName,
        password: invitePassword,
        role_name: inviteRole,
      }),
    });
    setInviteEmail("");
    setInviteName("");
    setInvitePassword("");
    setMessage("Team member added.");
    await loadAll();
  };

  const handleRoleChange = async (userId: string, roleName: string) => {
    await apiFetch(`/api/v1/users/${userId}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role_name: roleName }),
    });
    setMessage("Role updated.");
    await loadAll();
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    await apiFetch("/api/v1/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPw, new_password: newPw }),
    });
    setCurrentPw("");
    setNewPw("");
    setMessage("Password updated.");
  };

  const handleDsarExport = async () => {
    const data = await apiFetch<Record<string, unknown>>("/api/v1/tenants/current/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "growlocal_workspace_export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteWorkspace = async () => {
    if (!window.confirm("Permanently delete this workspace and all tenant data?")) return;
    await apiFetch("/api/v1/tenants/current", { method: "DELETE" });
    clearStoredTokens();
    router.push("/");
  };

  return (
    <AppShell tenantName={tenant?.name} userEmail={user?.email}>
      <div className="mx-auto max-w-4xl space-y-6">
        <h1 className="text-2xl font-bold text-brand-navy">Workspace Settings</h1>

        {message && (
          <div className="rounded-lg bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
            {message}
          </div>
        )}

        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-brand-navy">Tenant Details</h2>
          <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-slate-500">Workspace Name</dt>
              <dd className="font-medium">{tenant?.name ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Data Residency</dt>
              <dd className="font-medium">{tenant?.data_residency_region ?? "ca-central-1"}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Locations</dt>
              <dd className="font-medium">
                {locations.map((l) => `${l.city}, ${l.province}`).join(" · ") || "—"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Your Role</dt>
              <dd className="font-medium capitalize">{user?.role_name ?? "—"}</dd>
            </div>
          </dl>
        </div>

        {(user?.role_name === "owner" || user?.role_name === "manager") && (
          <div className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold text-brand-navy">Team Management</h2>
            <form onSubmit={handleInvite} className="mt-3 grid gap-2 sm:grid-cols-5">
              <input
                type="text"
                required
                value={inviteName}
                onChange={(e) => setInviteName(e.target.value)}
                placeholder="Full name"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="Email"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="password"
                required
                minLength={8}
                value={invitePassword}
                onChange={(e) => setInvitePassword(e.target.value)}
                placeholder="Temp password"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <select
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value)}
                className="rounded-lg border border-slate-300 px-2 py-2 text-xs"
              >
                <option value="viewer">Viewer</option>
                <option value="manager">Manager</option>
                <option value="agency_advisor">Agency Advisor</option>
              </select>
              <button
                type="submit"
                className="rounded-lg bg-brand-navy px-3 py-2 text-xs font-semibold text-white"
              >
                Add Member
              </button>
            </form>

            <ul className="mt-4 divide-y divide-slate-100 text-sm">
              {team.map((m) => (
                <li key={m.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <div>
                    <span className="font-medium">{m.full_name}</span>{" "}
                    <span className="text-xs text-slate-500">({m.email})</span>
                  </div>
                  {user?.role_name === "owner" && m.id !== user.id ? (
                    <select
                      value={m.role_name}
                      onChange={(e) => handleRoleChange(m.id, e.target.value)}
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                    >
                      <option value="owner">owner</option>
                      <option value="manager">manager</option>
                      <option value="viewer">viewer</option>
                      <option value="agency_advisor">agency_advisor</option>
                    </select>
                  ) : (
                    <span className="text-xs capitalize text-slate-500">{m.role_name}</span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-brand-navy">Change Password</h2>
          <form onSubmit={handleChangePassword} className="mt-3 flex flex-wrap gap-3">
            <input
              type="password"
              required
              value={currentPw}
              onChange={(e) => setCurrentPw(e.target.value)}
              placeholder="Current password"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="password"
              required
              minLength={8}
              value={newPw}
              onChange={(e) => setNewPw(e.target.value)}
              placeholder="New password (min 8)"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white"
            >
              Update Password
            </button>
          </form>
        </div>

        {user?.role_name === "owner" && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold text-brand-navy">
              Privacy &amp; Data Rights (PIPEDA / Quebec Law 25)
            </h2>
            <div className="mt-4 flex flex-wrap gap-3">
              <button
                onClick={handleDsarExport}
                className="rounded-lg border border-brand-navy px-4 py-2 text-xs font-semibold text-brand-navy"
              >
                Export Workspace Data (JSON)
              </button>
              <button
                onClick={handleDeleteWorkspace}
                className="rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Delete Workspace Permanently
              </button>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
