"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, AlertTriangle, HelpCircle, ShieldCheck, FileText, GitCompare } from "lucide-react";

const SAMPLE_SOURCE = `Hi team, we need a five-page marketing website for our B2B launch.
It should feel modern and launch quickly. No mobile app needed right now.`;

const SAMPLE_ITEMS = [
  {
    id: "p1",
    title: "Five-page marketing website",
    classification: "confirmed" as const,
    quote: "five-page marketing website",
    note: "Explicitly stated deliverable.",
  },
  {
    id: "p2",
    title: "Visual style ('modern') & timeline ('quickly')",
    classification: "unclear" as const,
    quote: "feel modern and launch quickly",
    note: "Subjective terms — requires client clarification before commitment.",
  },
  {
    id: "p3",
    title: "Mobile application",
    classification: "excluded" as const,
    quote: "No mobile app needed right now",
    note: "Explicit scope exclusion preserved.",
  },
  {
    id: "p4",
    title: "Hosting & domain ownership",
    classification: "missing" as const,
    quote: "",
    note: "No supporting phrase — not stated in the original request.",
  },
];

export default function LandingPage() {
  const [activeId, setActiveId] = useState<string>("p1");
  const activeItem = SAMPLE_ITEMS.find((i) => i.id === activeId) || SAMPLE_ITEMS[0];

  useEffect(() => {
    const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";
    const healthUrl = `${apiBase.replace(/\/api\/v1\/?$/, "")}/health`;
    fetch(healthUrl, { mode: "no-cors" }).catch(() => {});
  }, []);

  const renderPreviewSource = () => {
    if (!activeItem.quote) return SAMPLE_SOURCE;
    const idx = SAMPLE_SOURCE.indexOf(activeItem.quote);
    if (idx === -1) return SAMPLE_SOURCE;
    return (
      <>
        {SAMPLE_SOURCE.slice(0, idx)}
        <mark className="rounded bg-[#2563EB]/15 px-1 py-0.5 font-medium text-[#0F172A] ring-1 ring-[#2563EB]/40">
          {activeItem.quote}
        </mark>
        {SAMPLE_SOURCE.slice(idx + activeItem.quote.length)}
      </>
    );
  };

  return (
    <div className="min-h-screen bg-[#FAFAFA] text-[#0F172A]">
      {/* Navigation */}
      <header className="sticky top-0 z-20 border-b border-[#E5E7EB] bg-[#FAFAFA]/90 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-3 py-4 sm:px-6">
          <Link href="/" className="flex shrink-0 items-center gap-2 font-semibold tracking-tight text-[#0F172A]">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[#2563EB] text-xs font-bold text-white">
              B
            </span>
            <span>BriefReady</span>
          </Link>
          <nav aria-label="Primary" className="hidden md:flex items-center gap-7 text-sm text-[#64748B]">
            <a href="#how-it-works" className="hover:text-[#0F172A] transition-colors">How it works</a>
            <a href="#capabilities" className="hover:text-[#0F172A] transition-colors">Capabilities</a>
            <a href="#methodology" className="hover:text-[#0F172A] transition-colors">Methodology</a>
          </nav>
          <div className="flex items-center gap-2 sm:gap-3">
            <Link
              href="/workspace"
              className="whitespace-nowrap text-xs font-medium text-[#64748B] hover:text-[#0F172A] transition-colors sm:text-sm"
            >
              Sign in
            </Link>
            <Link
              href="/workspace"
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#2563EB] px-2.5 py-2 text-xs font-medium text-white hover:bg-[#1D4ED8] transition-colors sm:px-3.5 sm:text-sm"
            >
              Start building a brief
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero Section */}
        <section className="mx-auto max-w-6xl px-6 pt-16 pb-14 lg:pt-24 lg:pb-20">
          <div className="max-w-3xl space-y-6">
            <p className="text-xs font-mono uppercase tracking-widest text-[#2563EB]">
              Evidence-Backed Requirements Review
            </p>
            <h1 className="text-4xl font-semibold tracking-tight text-[#0F172A] sm:text-5xl leading-[1.12]">
              Turn vague project requests into clear, reviewable briefs.
            </h1>
            <p className="text-lg text-[#64748B] leading-relaxed">
              Extract requirements from client requests, surface uncertainty and missing information,
              preserve original evidence, and produce structured, editable project briefs without
              silently inventing scope.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                href="/workspace"
                className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-5 py-2.5 text-sm font-medium text-white hover:bg-[#1D4ED8] transition-colors"
              >
                Start building a brief
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center rounded-md border border-[#E5E7EB] bg-white px-5 py-2.5 text-sm font-medium text-[#0F172A] hover:border-[#64748B] transition-colors"
              >
                See how it works
              </a>
            </div>
            <div className="rounded-md border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-900 leading-relaxed">
              Since we hosted the backend on Render&apos;s free tier, it may take a moment to wake up. Please{" "}
              <a
                href="https://briefready-api-zh2y.onrender.com/health"
                target="_blank"
                rel="noopener noreferrer"
                className="font-semibold underline hover:text-amber-950"
              >
                open this link to activate the backend first
              </a>
              ; if it doesn&apos;t respond immediately, try the sample test case{" "}
              <span className="text-amber-800">(for hackathon purpose only — will be fixed soon)</span>.
            </div>
          </div>

          {/* Deterministic Interactive Hero Preview */}
          <div className="mt-14 rounded-xl border border-[#E5E7EB] bg-white p-6 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E5E7EB] pb-3 mb-5">
              <span className="text-xs font-mono uppercase tracking-wider text-[#64748B]">
                Product Preview (Deterministic Sample)
              </span>
              <span className="text-xs text-[#64748B]">
                Click any extracted item to inspect its source evidence
              </span>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <div className="space-y-2">
                <div className="text-xs font-medium uppercase tracking-wider text-[#64748B]">
                  1. Original Client Request
                </div>
                <div className="rounded-lg border border-[#E5E7EB] bg-[#FAFAFA] p-4 text-sm leading-relaxed text-[#0F172A] whitespace-pre-wrap">
                  {renderPreviewSource()}
                </div>
                <p className="text-xs text-[#64748B] pt-1">{activeItem.note}</p>
              </div>

              <div className="space-y-2">
                <div className="text-xs font-medium uppercase tracking-wider text-[#64748B]">
                  2. Classified Extraction
                </div>
                <div className="space-y-2">
                  {SAMPLE_ITEMS.map((item) => {
                    const selected = item.id === activeId;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => setActiveId(item.id)}
                        className={`w-full text-left rounded-lg border p-3 transition-colors ${
                          selected
                            ? "border-[#2563EB] bg-[#2563EB]/[0.03]"
                            : "border-[#E5E7EB] bg-white hover:border-[#64748B]/50"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-sm font-medium text-[#0F172A]">{item.title}</span>
                          <span className="text-[11px] font-mono uppercase px-2 py-0.5 rounded border border-[#E5E7EB] bg-[#FAFAFA] text-[#0F172A]">
                            {item.classification}
                          </span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* How it works */}
        <section id="how-it-works" className="border-t border-[#E5E7EB] bg-white py-16">
          <div className="mx-auto max-w-6xl px-6">
            <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A] mb-8">
              How BriefReady works
            </h2>
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { step: "01", title: "Paste request", desc: "Submit raw client emails, chat threads, or notes without reformatting." },
                { step: "02", title: "Verify evidence", desc: "Every confirmed or unclear item is matched verbatim against the original text." },
                { step: "03", title: "Resolve gaps", desc: "Review contradictions, missing decisions, and prioritised P0/P1/P2 questions." },
                { step: "04", title: "Approve & export", desc: "Edit requirements, track provenance, compare revisions, and export to Markdown or PDF." },
              ].map((s) => (
                <div key={s.step} className="rounded-lg border border-[#E5E7EB] bg-[#FAFAFA] p-5 space-y-2">
                  <span className="text-xs font-mono text-[#2563EB]">{s.step}</span>
                  <h3 className="text-sm font-semibold text-[#0F172A]">{s.title}</h3>
                  <p className="text-xs text-[#64748B] leading-relaxed">{s.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Capabilities */}
        <section id="capabilities" className="border-t border-[#E5E7EB] py-16">
          <div className="mx-auto max-w-6xl px-6">
            <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A] mb-8">
              Built for precision scoping
            </h2>
            <div className="grid gap-6 md:grid-cols-3">
              {[
                { icon: CheckCircle2, title: "Evidence-backed extraction", desc: "Confirmed and unclear items require exact substring matches resolved by the backend." },
                { icon: AlertTriangle, title: "Contradiction & exclusion tracking", desc: "Conflicting statements and explicit exclusions are preserved without silent overrides." },
                { icon: HelpCircle, title: "Domain-aware questions", desc: "Prioritised P0/P1/P2 client questions tailored to software, design, marketing, and more." },
                { icon: FileText, title: "Editable brief & checklist", desc: "Unresolved fields stay visibly marked 'To be confirmed' until you approve them." },
                { icon: GitCompare, title: "Revision history & diff", desc: "Compare persisted snapshots to see added, removed, and modified requirements." },
                { icon: ShieldCheck, title: "Provenance integrity", desc: "Clear separation between AI-generated, user-edited, and user-approved decisions." },
              ].map((c) => (
                <div key={c.title} className="rounded-lg border border-[#E5E7EB] bg-white p-5 space-y-2">
                  <c.icon className="h-4 w-4 text-[#2563EB]" />
                  <h3 className="text-sm font-semibold text-[#0F172A]">{c.title}</h3>
                  <p className="text-xs text-[#64748B] leading-relaxed">{c.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Trust & Methodology */}
        <section id="methodology" className="border-t border-[#E5E7EB] bg-white py-16">
          <div className="mx-auto max-w-4xl px-6 text-center space-y-4">
            <p className="text-xs font-mono uppercase tracking-widest text-[#2563EB]">
              Trust & Methodology
            </p>
            <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A]">
              AI proposes interpretations. Deterministic validation enforces the rules.
            </h2>
            <p className="text-sm text-[#64748B] leading-relaxed">
              BriefReady never treats AI output as ground truth. Every supporting quote is verified
              character-for-character against your immutable source text, invalid evidence fails closed,
              and you remain in full control of what becomes a confirmed commitment.
            </p>
            <div className="pt-4">
              <Link
                href="/workspace"
                className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-5 py-2.5 text-sm font-medium text-white hover:bg-[#1D4ED8] transition-colors"
              >
                Open BriefReady Workspace
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#E5E7EB] py-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 text-xs text-[#64748B]">
          <span>BriefReady — Evidence-backed project brief review.</span>
          <Link href="/workspace" className="hover:text-[#0F172A]">
            Launch Workspace
          </Link>
        </div>
      </footer>
    </div>
  );
}
