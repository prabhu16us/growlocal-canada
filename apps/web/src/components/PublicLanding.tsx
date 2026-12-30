"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { LABELS, Locale } from "@/lib/i18n";

const MODULES = [
  {
    title: "Local Visibility Intelligence",
    desc: "Track Google Business Profile views, local keywords, Maps rankings, and geo-grid heatmaps across Canadian service areas.",
  },
  {
    title: "Reputation Intelligence",
    desc: "Monitor Google reviews, get negative review alerts, and approve AI-drafted responses before publication.",
  },
  {
    title: "Lead & Call Intelligence",
    desc: "Capture web forms and calls, catch missed calls fast, and measure response times and Cost-Per-Lead (CPL).",
  },
  {
    title: "FSM Revenue Attribution",
    desc: "Integrate with Jobber, Housecall Pro, or ServiceTitan to connect marketing channels to booked jobs and revenue.",
  },
  {
    title: "AI Business Advisor",
    desc: "Receive evidence-grounded recommendations with supporting data, confidence levels, and data limitations.",
  },
  {
    title: "Customer Retention & LTV",
    desc: "Identify repeat customers, seasonal HVAC/plumbing maintenance opportunities, and estimated lifetime value.",
  },
];

const PLANS = [
  {
    name: "Local Presence",
    price: "$79",
    desc: "GBP monitoring, local rank tracking, and review monitoring.",
  },
  {
    name: "Growth Intelligence",
    price: "$149",
    desc: "Adds Lead & Call Intelligence and approval-gated review replies.",
  },
  {
    name: "Business Growth",
    price: "$249",
    desc: "Adds Jobber/FSM revenue attribution, AI Business Advisor, and Retention LTV.",
    highlighted: true,
  },
  {
    name: "Managed Growth",
    price: "$499+",
    desc: "Multi-location support and dedicated onboarding.",
  },
];

const NAV_DROPDOWNS: Record<
  string,
  { href: string; items: Array<{ title: string; subtitle: string; href: string }> }
> = {
  Platform: {
    href: "#platform",
    items: [
      {
        title: "Local Visibility Intelligence",
        subtitle: "GBP insights, Maps rank & geo-grid heatmaps",
        href: "#platform",
      },
      {
        title: "Reputation Intelligence",
        subtitle: "Google reviews & approval-gated AI replies",
        href: "#platform",
      },
      {
        title: "Lead & Call Intelligence",
        subtitle: "Form tracking, missed-call alerts & CPL",
        href: "#platform",
      },
      {
        title: "FSM Revenue Attribution",
        subtitle: "Jobber, Housecall Pro & ServiceTitan sync",
        href: "#platform",
      },
      {
        title: "AI Business Advisor",
        subtitle: "Evidence-grounded 6-part recommendations",
        href: "#platform",
      },
      {
        title: "Customer Retention & LTV",
        subtitle: "Repeat jobs, maintenance & reactivation",
        href: "#platform",
      },
    ],
  },
  "How It Works": {
    href: "#how-it-works",
    items: [
      {
        title: "7-Step Revenue Funnel",
        subtitle: "Visitor → Enquiry → Estimate → Booked → Revenue",
        href: "#how-it-works",
      },
      {
        title: "Connect Your Stack",
        subtitle: "OAuth for Google & read-only FSM sync",
        href: "#how-it-works",
      },
      {
        title: "Canadian Privacy First",
        subtitle: "Built for PIPEDA, Quebec Law 25 & CASL",
        href: "#how-it-works",
      },
    ],
  },
  Pricing: {
    href: "#pricing",
    items: [
      {
        title: "Local Presence — $79 CAD/mo",
        subtitle: "GBP monitoring, local rank & reviews",
        href: "#pricing",
      },
      {
        title: "Growth Intelligence — $149 CAD/mo",
        subtitle: "Adds Lead & Call Intelligence",
        href: "#pricing",
      },
      {
        title: "Business Growth — $249 CAD/mo",
        subtitle: "Adds FSM revenue attribution & AI Advisor",
        href: "#pricing",
      },
      {
        title: "Managed Growth — $499+ CAD/mo",
        subtitle: "Multi-location & dedicated onboarding",
        href: "#pricing",
      },
    ],
  },
};

export function PublicLanding() {
  const [locale, setLocale] = useState<Locale>("en");
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [demoSubmitted, setDemoSubmitted] = useState(false);
  const [demoError, setDemoError] = useState<string | null>(null);
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const t = LABELS[locale];

  const handleDemoSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!company.trim() || !email.trim()) return;
    setDemoError(null);
    try {
      await apiFetch("/api/v1/public/demo-requests", {
        method: "POST",
        body: JSON.stringify({
          company_name: company.trim(),
          work_email: email.trim(),
        }),
      });
      setDemoSubmitted(true);
    } catch (err) {
      setDemoError(err instanceof Error ? err.message : "Could not submit request");
    }
  };

  return (
    <div className="min-h-screen bg-brand-bg text-brand-navy">
      {/* Top Navigation */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link href="/" className="text-xl font-bold tracking-tight text-brand-navy">
            GrowLocal <span className="text-brand-blue">Canada</span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 md:flex">
            {Object.entries(NAV_DROPDOWNS).map(([label, menu]) => (
              <div
                key={label}
                className="relative"
                onMouseEnter={() => setOpenMenu(label)}
                onMouseLeave={() => setOpenMenu(null)}
              >
                <a
                  href={menu.href}
                  onClick={() => setOpenMenu(null)}
                  className="inline-flex items-center gap-1 py-1 hover:text-brand-navy"
                >
                  <span>{label}</span>
                  <span className="text-[10px] text-slate-400">▼</span>
                </a>

                {openMenu === label && (
                  <div className="absolute left-0 top-full z-30 w-72 pt-2">
                    <div className="rounded-xl border border-slate-200 bg-white p-2 shadow-lg">
                      {menu.items.map((item) => (
                        <a
                          key={item.title}
                          href={item.href}
                          onClick={() => setOpenMenu(null)}
                          className="block rounded-lg px-3 py-2 transition hover:bg-brand-bg"
                        >
                          <div className="text-xs font-semibold text-brand-navy">
                            {item.title}
                          </div>
                          <div className="mt-0.5 text-[11px] text-slate-500">
                            {item.subtitle}
                          </div>
                        </a>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
            <a href="#demo" className="py-1 hover:text-brand-navy">
              Book a Demo
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setLocale(locale === "en" ? "fr" : "en")}
              className="rounded-md border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              {locale === "en" ? "FR" : "EN"}
            </button>
            <Link
              href="/login"
              className="rounded-lg border border-brand-navy px-4 py-2 text-sm font-semibold text-brand-navy hover:bg-slate-50"
            >
              {t.clientLogin}
            </Link>
            <Link
              href="/register"
              className="rounded-lg bg-brand-blue px-4 py-2 text-sm font-semibold text-white hover:bg-brand-navy"
            >
              {t.getStarted}
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="bg-brand-navy px-6 py-20 text-white">
        <div className="mx-auto max-w-4xl text-center">
          <span className="inline-block rounded-full bg-brand-teal/20 px-3 py-1 text-xs font-semibold text-brand-teal">
            {t.heroBadge}
          </span>
          <h1 className="mt-5 text-4xl font-bold tracking-tight sm:text-5xl">
            {t.heroTitle}
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base text-white/80">
            GrowLocal connects local Google visibility, reviews, leads, and your contractor
            management platform into one clear growth intelligence dashboard.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <a
              href="#demo"
              className="rounded-lg bg-brand-teal px-6 py-3 text-sm font-bold text-brand-navy hover:opacity-90"
            >
              Book a Demo
            </a>
            <Link
              href="/register"
              className="rounded-lg border border-white/30 px-6 py-3 text-sm font-semibold text-white hover:bg-white/10"
            >
              Try Demo Workspace
            </Link>
          </div>
        </div>
      </section>

      {/* Platform Modules */}
      <section id="platform" className="mx-auto max-w-6xl px-6 py-16">
        <div className="text-center">
          <h2 className="text-2xl font-bold sm:text-3xl">
            Complete Contractor Growth Intelligence
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            More than an SEO dashboard — built to integrate with Jobber, Housecall Pro, and ServiceTitan.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {MODULES.map((m) => (
            <div key={m.title} className="rounded-xl bg-white p-6 shadow-sm">
              <h3 className="text-base font-bold text-brand-navy">{m.title}</h3>
              <p className="mt-2 text-sm text-slate-600">{m.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="bg-white px-6 py-16">
        <div className="mx-auto max-w-5xl text-center">
          <h2 className="text-2xl font-bold sm:text-3xl">
            From Local Search to Booked Revenue
          </h2>
          <div className="mt-8 grid gap-3 sm:grid-cols-7">
            {[
              "Website Visitor",
              "Enquiry",
              "Qualified Lead",
              "Estimate Sent",
              "Job Booked",
              "Job Completed",
              "Revenue",
            ].map((step, i) => (
              <div
                key={step}
                className="rounded-lg bg-brand-bg p-3 text-xs font-semibold text-brand-navy"
              >
                <div className="text-brand-blue">Step {i + 1}</div>
                <div className="mt-1">{step}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="mx-auto max-w-6xl px-6 py-16">
        <div className="text-center">
          <h2 className="text-2xl font-bold sm:text-3xl">
            Pricing Hypotheses (CAD / Month)
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Transparent Canadian pricing designed for growing trades businesses.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {PLANS.map((p) => (
            <div
              key={p.name}
              className={`flex flex-col justify-between rounded-xl bg-white p-6 shadow-sm ${
                p.highlighted ? "ring-2 ring-brand-blue" : ""
              }`}
            >
              <div>
                <h3 className="font-bold text-brand-navy">{p.name}</h3>
                <p className="mt-2 text-3xl font-bold text-brand-blue">
                  {p.price} <span className="text-xs font-normal text-slate-500">CAD/mo</span>
                </p>
                <p className="mt-3 text-sm text-slate-600">{p.desc}</p>
              </div>
              <Link
                href="/register"
                className="mt-6 block rounded-lg bg-brand-navy py-2 text-center text-xs font-semibold text-white hover:bg-brand-blue"
              >
                Start Free Workspace
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* Demo Enquiry */}
      <section id="demo" className="bg-white px-6 py-16">
        <div className="mx-auto max-w-xl rounded-2xl bg-brand-bg p-8">
          <h2 className="text-xl font-bold text-brand-navy">Request a Walkthrough</h2>
          <p className="mt-1 text-sm text-slate-600">
            See how GrowLocal connects your Google Business Profile and Jobber data.
          </p>
          {demoSubmitted ? (
            <div className="mt-4 rounded-lg bg-emerald-50 p-4 text-sm text-emerald-800">
              Thanks! Your demo request for <strong>{company}</strong> has been recorded. You can
              also{" "}
              <Link href="/register" className="font-semibold underline">
                create a test workspace
              </Link>{" "}
              right away.
            </div>
          ) : (
            <form onSubmit={handleDemoSubmit} className="mt-5 space-y-3">
              <input
                type="text"
                required
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                placeholder="Company Name (e.g. Maple Leaf Plumbing)"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Work Email"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-brand-blue py-2.5 text-sm font-semibold text-white hover:bg-brand-navy"
              >
                {t.bookDemo}
              </button>
              {demoError && (
                <p className="text-xs text-red-600">{demoError}</p>
              )}
            </form>
          )}
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-white px-6 py-8 text-center text-xs text-slate-500">
        GrowLocal Canada · Built with Canadian Privacy (PIPEDA, Quebec Law 25 &amp; CASL) in mind.
      </footer>
    </div>
  );
}
