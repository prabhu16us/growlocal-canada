"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearStoredTokens } from "@/lib/api";

const NAV_ITEMS = [
  { label: "Overview", href: "/", enabled: true },
  { label: "Visibility", href: "/visibility", enabled: true },
  { label: "Reputation", href: "/reputation", enabled: true },
  { label: "Leads", href: "#phase-3", enabled: false },
  { label: "Business Growth", href: "#phase-4", enabled: false },
  { label: "Customers", href: "#phase-6", enabled: false },
  { label: "AI Advisor", href: "#phase-5", enabled: false },
  { label: "Reports", href: "#phase-2", enabled: false },
  { label: "Integrations", href: "/integrations", enabled: true },
  { label: "Settings", href: "/settings", enabled: true },
];

export function AppShell({
  children,
  tenantName,
  userEmail,
}: {
  children: React.ReactNode;
  tenantName?: string;
  userEmail?: string;
}) {
  const pathname = usePathname();
  const router = useRouter();

  const handleLogout = () => {
    clearStoredTokens();
    router.push("/login");
  };

  return (
    <div className="flex min-h-screen bg-brand-bg text-brand-navy">
      <aside className="hidden w-64 flex-col bg-brand-navy text-white md:flex">
        <div className="border-b border-white/10 px-6 py-5">
          <div className="text-lg font-bold tracking-tight">
            GrowLocal <span className="text-brand-teal">CA</span>
          </div>
          <p className="mt-1 truncate text-xs text-white/70">
            {tenantName || "Phase 1 Foundation"}
          </p>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            if (!item.enabled) {
              return (
                <div
                  key={item.label}
                  className="flex items-center justify-between rounded-lg px-3 py-2 text-sm text-white/40"
                >
                  <span>{item.label}</span>
                  <span className="rounded bg-white/10 px-1.5 py-0.5 text-[10px]">
                    Soon
                  </span>
                </div>
              );
            }
            return (
              <Link
                key={item.label}
                href={item.href}
                className={`block rounded-lg px-3 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-brand-blue text-white"
                    : "text-white/80 hover:bg-white/10 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4 text-xs">
          {userEmail && (
            <p className="mb-2 truncate text-white/70">{userEmail}</p>
          )}
          <button
            onClick={handleLogout}
            className="w-full rounded-md border border-white/20 px-3 py-1.5 text-left text-white/90 hover:bg-white/10"
          >
            Sign out
          </button>
        </div>
      </aside>

      <main className="flex-1 p-6 md:p-8">{children}</main>
    </div>
  );
}
