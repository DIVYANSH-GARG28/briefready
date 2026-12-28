"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileText,
  AlertCircle,
  CheckCircle2,
  HelpCircle,
  Sparkles,
  ShieldCheck,
  Search,
  Download,
  Copy,
  Printer,
  GitCompare,
} from "lucide-react";
import type { Session } from "@supabase/supabase-js";
import type { AnalysisResponse, EvidenceSpan, RequirementItem } from "@/types/analysis";
import { splitByCodePointSpan } from "@/lib/unicode";
import { getSupabaseClient } from "@/lib/supabase";
import {
  downloadMarkdownFile,
  formatBriefMarkdown,
  formatQuestionsMarkdown,
} from "@/lib/export";
import { computeRevisionDiff, type BriefRevisionRecord } from "@/lib/diff";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

const EXAMPLE_REQUEST = `Hi! We need a 🚀 five-page marketing website for our B2B SaaS launch.
It should feel modern and load quickly. No mobile app needed right now.
We also need a contact form that sends leads to our team.`;

export default function WorkspacePage() {
  const [sourceText, setSourceText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [selectedReq, setSelectedReq] = useState<RequirementItem | null>(null);
  const [activeSpan, setActiveSpan] = useState<EvidenceSpan | null>(null);
  const [activeTab, setActiveTab] = useState<"review" | "brief" | "checklist" | "diff">("review");
  const [checklist, setChecklist] = useState<{ id: string; text: string; done: boolean; source: "ai" | "user" }[]>([]);
  const [newChecklistItem, setNewChecklistItem] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Auth & Persistence state
  const [session, setSession] = useState<Session | null>(null);
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authMsg, setAuthMsg] = useState<string | null>(null);
  const [savedBriefs, setSavedBriefs] = useState<{ id: string; title: string; domain: string; version: number }[]>([]);
  const [activeBriefId, setActiveBriefId] = useState<string | null>(null);
  const [activeBriefVersion, setActiveBriefVersion] = useState<number>(1);
  const [revisions, setRevisions] = useState<BriefRevisionRecord[]>([]);
  const [revAId, setRevAId] = useState<string>("");
  const [revBId, setRevBId] = useState<string>("");

  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const sb = getSupabaseClient();
    if (!sb) return;
    sb.auth.getSession().then(({ data }) => {
      setSession(data.session);
      if (data.session) fetchSavedBriefs(data.session.access_token);
    });
    const { data: sub } = sb.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession);
      if (newSession) {
        fetchSavedBriefs(newSession.access_token);
      } else {
        setSavedBriefs([]);
        setActiveBriefId(null);
        setRevisions([]);
      }
    });
    return () => {
      sub.subscription.unsubscribe();
      abortRef.current?.abort();
    };
  }, []);

  function flashStatus(msg: string) {
    setStatusMsg(msg);
    setTimeout(() => setStatusMsg(null), 2500);
  }

  async function copyText(text: string, successMessage: string) {
    try {
      if (!navigator.clipboard) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(text);
      flashStatus(successMessage);
    } catch {
      flashStatus("Clipboard unavailable");
    }
  }

  async function fetchSavedBriefs(token: string) {
    try {
      const res = await fetch(`${API_BASE}/briefs`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSavedBriefs(data.items || []);
      }
    } catch {
      // ignore background list error
    }
  }

  async function fetchRevisions(briefId: string, token: string) {
    const res = await fetch(`${API_BASE}/briefs/${briefId}/revisions`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const list: BriefRevisionRecord[] = await res.json();
      setRevisions(list);
      if (list.length >= 2) {
        setRevAId(list[0].id);
        setRevBId(list[list.length - 1].id);
      } else if (list.length === 1) {
        setRevAId(list[0].id);
        setRevBId(list[0].id);
      }
    }
  }

  async function handleLoadBrief(briefId: string) {
    if (!session) return;
    const res = await fetch(`${API_BASE}/briefs/${briefId}`, {
      headers: { Authorization: `Bearer ${session.access_token}` },
    });
    if (!res.ok) return;
    const data = await res.json();
    setActiveBriefId(data.id);
    setActiveBriefVersion(data.version);
    const content = data.brief_content || {};
    setAnalysis({
      analysis_id: data.id,
      processing_status: "completed",
      domain: data.domain,
      source_hash: "",
      source_text: content.source_text || "",
      requirements: content.requirements || [],
      questions: content.questions || [],
      contradictions: content.contradictions || [],
      is_guest: false,
    });
    setChecklist(content.checklist || []);
    setSelectedReq(content.requirements?.[0] ?? null);
    setActiveSpan(content.requirements?.[0]?.evidence?.[0] ?? null);
    await fetchRevisions(data.id, session.access_token);
    flashStatus(`Loaded v${data.version}`);
  }

  async function handleSaveOrUpdateBrief() {
    if (!session || !analysis) return;
    const payloadContent = {
      source_text: analysis.source_text,
      requirements: analysis.requirements,
      questions: analysis.questions,
      contradictions: analysis.contradictions,
      checklist,
    };

    if (activeBriefId) {
      const res = await fetch(`${API_BASE}/briefs/${activeBriefId}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({
          brief_content: payloadContent,
          expected_version: activeBriefVersion,
          provenance: "user_edited",
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        setActiveBriefVersion(updated.version);
        await fetchSavedBriefs(session.access_token);
        await fetchRevisions(activeBriefId, session.access_token);
        flashStatus(`Saved v${updated.version}`);
      } else if (res.status === 409) {
        setError("Version conflict: this brief was updated elsewhere. Reload to get the latest version.");
      }
    } else {
      const res = await fetch(`${API_BASE}/briefs`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({
          title: `Brief: ${analysis.domain}`,
          domain: analysis.domain,
          brief_content: payloadContent,
        }),
      });
      if (res.ok) {
        const created = await res.json();
        setActiveBriefId(created.id);
        setActiveBriefVersion(created.version);
        await fetchSavedBriefs(session.access_token);
        await fetchRevisions(created.id, session.access_token);
        flashStatus("Saved Brief");
      }
    }
  }

  async function handleSignIn(isSignUp: boolean) {
    const sb = getSupabaseClient();
    if (!sb) {
      setAuthMsg("Supabase publishable key not configured in .env.local.");
      return;
    }
    setAuthMsg(null);
    const fn = isSignUp
      ? sb.auth.signUp({ email: authEmail, password: authPassword })
      : sb.auth.signInWithPassword({ email: authEmail, password: authPassword });
    const { error: authErr } = await fn;
    if (authErr) setAuthMsg(authErr.message);
    else if (isSignUp) setAuthMsg("Check your email or sign in.");
  }

  async function handleSignOut() {
    const sb = getSupabaseClient();
    if (sb) await sb.auth.signOut();
    setSession(null);
    setSavedBriefs([]);
    setActiveBriefId(null);
    setRevisions([]);
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    if (sourceText.trim().length < 10) {
      setError("Please enter at least 10 characters of a project request.");
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    setSelectedReq(null);
    setActiveSpan(null);
    setActiveBriefId(null);
    setRevisions([]);

    try {
      const idempotencyKey = crypto.randomUUID();
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (session?.access_token) {
        headers["Authorization"] = `Bearer ${session.access_token}`;
      }
      const res = await fetch(`${API_BASE}/analyses`, {
        method: "POST",
        headers,
        body: JSON.stringify({ source_text: sourceText, idempotency_key: idempotencyKey }),
        signal: controller.signal,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Analysis failed.");
      }
      setAnalysis(data);
      setChecklist(
        (data.requirements || [])
          .filter((r: RequirementItem) => r.classification === "confirmed" && !(r.notes || "").includes("Explicitly excluded"))
          .map((r: RequirementItem) => ({
            id: r.id,
            text: r.title,
            done: false,
            source: "ai" as const,
          }))
      );
      if (data.requirements?.length > 0) {
        setSelectedReq(data.requirements[0]);
        setActiveSpan(data.requirements[0].evidence?.[0] ?? null);
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }
      setError(err instanceof Error ? err.message : "Unable to reach analysis service.");
    } finally {
      setLoading(false);
    }
  }

  function updateRequirement(id: string, patch: Partial<RequirementItem>) {
    setAnalysis((prev) => {
      if (!prev) return prev;
      const updated = prev.requirements.map((r) => (r.id === id ? { ...r, ...patch } : r));
      return { ...prev, requirements: updated };
    });
    setSelectedReq((prev) => (prev && prev.id === id ? { ...prev, ...patch } : prev));
  }

  const badgeStyle = (cls: RequirementItem["classification"]) => {
    if (cls === "confirmed") return "bg-emerald-50 text-emerald-800 border-emerald-200";
    if (cls === "unclear") return "bg-amber-50 text-amber-800 border-amber-200";
    return "bg-slate-100 text-slate-700 border-slate-200";
  };

  const renderHighlightedSource = () => {
    if (!analysis) return null;
    if (!activeSpan) {
      return <p className="whitespace-pre-wrap text-sm leading-relaxed text-[#0F172A]">{analysis.source_text}</p>;
    }
    const { before, match, after } = splitByCodePointSpan(
      analysis.source_text,
      activeSpan.start_offset,
      activeSpan.end_offset
    );
    return (
      <p className="whitespace-pre-wrap text-sm leading-relaxed text-[#0F172A]">
        {before}
        <mark className="rounded bg-[#2563EB]/15 px-1 py-0.5 font-medium text-[#0F172A] ring-1 ring-[#2563EB]/40">
          {match}
        </mark>
        {after}
      </p>
    );
  };

  const revA = revisions.find((r) => r.id === revAId);
  const revB = revisions.find((r) => r.id === revBId);
  const revisionDiffs = revA && revB ? computeRevisionDiff(revA, revB) : [];

  return (
    <div className="min-h-screen bg-[#FAFAFA] text-[#0F172A] flex flex-col lg:flex-row print:block">
      {/* Left Sidebar (hidden in print) */}
      <aside className="w-full lg:w-64 border-b lg:border-b-0 lg:border-r border-[#E5E7EB] bg-white p-5 flex flex-col justify-between print:hidden">
        <div>
          <Link href="/" className="flex items-center gap-2 mb-8">
            <div className="h-7 w-7 rounded-md bg-[#2563EB] flex items-center justify-center text-white font-semibold text-sm">
              B
            </div>
            <span className="font-semibold tracking-tight text-base">BriefReady</span>
          </Link>

          <nav aria-label="Workspace" className="space-y-1.5 text-sm">
            <button
              type="button"
              onClick={() => {
                setAnalysis(null);
                setSelectedReq(null);
                setActiveSpan(null);
                setActiveBriefId(null);
                setRevisions([]);
                setError(null);
              }}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-md bg-[#FAFAFA] border border-[#E5E7EB] font-medium text-[#0F172A] hover:border-[#2563EB]/50 transition-colors"
            >
              <FileText className="w-4 h-4 text-[#2563EB]" />
              New Review
            </button>
            <button
              type="button"
              onClick={() => setSourceText(EXAMPLE_REQUEST)}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-md text-[#64748B] hover:text-[#0F172A] hover:bg-[#FAFAFA] transition-colors"
            >
              <Sparkles className="w-4 h-4" />
              Load Example Request
            </button>
          </nav>
        </div>

        <div className="mt-8 pt-4 border-t border-[#E5E7EB] text-xs text-[#64748B] space-y-2.5">
          {session ? (
            <div className="space-y-2">
              <div className="font-medium text-[#0F172A] truncate">{session.user.email}</div>
              {analysis && (
                <button
                  type="button"
                  onClick={handleSaveOrUpdateBrief}
                  className="w-full rounded-md bg-[#2563EB] px-2.5 py-1.5 text-xs font-medium text-white hover:bg-[#1D4ED8]"
                >
                  {activeBriefId ? `Save Revision (v${activeBriefVersion + 1})` : "Save Brief"}
                </button>
              )}
              {savedBriefs.length > 0 && (
                <div className="space-y-1 pt-1">
                  <div className="text-[11px] uppercase tracking-wider font-medium">Saved Briefs</div>
                  {savedBriefs.map((b) => (
                    <button
                      key={b.id}
                      type="button"
                      onClick={() => handleLoadBrief(b.id)}
                      className={`w-full text-left truncate text-[11px] py-1 px-1.5 rounded ${
                        activeBriefId === b.id ? "bg-[#2563EB]/10 text-[#2563EB] font-medium" : "text-[#0F172A] hover:bg-[#FAFAFA]"
                      }`}
                    >
                      • {b.title} (v{b.version})
                    </button>
                  ))}
                </div>
              )}
              <button
                type="button"
                onClick={handleSignOut}
                className="text-xs text-[#64748B] hover:text-[#0F172A] underline"
              >
                Sign out
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 font-medium text-[#0F172A]">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-700" />
                Guest Mode (Stateless)
              </div>
              <input
                type="email"
                aria-label="Email"
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
                placeholder="Email"
                className="w-full rounded border border-[#E5E7EB] px-2 py-1 text-xs"
              />
              <input
                type="password"
                aria-label="Password"
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
                placeholder="Password"
                className="w-full rounded border border-[#E5E7EB] px-2 py-1 text-xs"
              />
              <div className="flex gap-1.5">
                <button
                  type="button"
                  onClick={() => handleSignIn(false)}
                  className="flex-1 rounded bg-[#0F172A] px-2 py-1 text-xs text-white"
                >
                  Sign in
                </button>
                <button
                  type="button"
                  onClick={() => handleSignIn(true)}
                  className="flex-1 rounded border border-[#E5E7EB] px-2 py-1 text-xs text-[#0F172A]"
                >
                  Sign up
                </button>
              </div>
              {authMsg && <p className="text-[11px] text-amber-700">{authMsg}</p>}
            </div>
          )}
        </div>
      </aside>

      {/* Main Canvas */}
      <main className="flex-1 p-6 lg:p-8 overflow-y-auto print:block print:w-full print:p-0 print:overflow-visible">
        <div className="max-w-3xl mx-auto space-y-6">
          <header className="space-y-1 print:hidden">
            <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">
              Document Intelligence Workspace
            </h1>
            <p className="text-sm text-[#64748B]">
              1. Source → 2. Evidence-Verified Analysis → 3. Editable Brief & Revisions.
            </p>
          </header>

          {/* Input Form (hidden in print) */}
          <form onSubmit={handleAnalyze} className="bg-white border border-[#E5E7EB] rounded-lg p-4 space-y-3 print:hidden">
            <label htmlFor="brief-input" className="block text-xs font-medium uppercase tracking-wider text-[#64748B]">
              1. Original Client Request
            </label>
            <textarea
              id="brief-input"
              rows={5}
              value={sourceText}
              onChange={(e) => setSourceText(e.target.value)}
              placeholder="Paste the client's email, chat message, or project request..."
              className="w-full rounded-md border border-[#E5E7EB] bg-[#FAFAFA] p-3 text-sm text-[#0F172A] placeholder:text-[#64748B] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/30 focus:border-[#2563EB]"
            />
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-[#64748B]">
                {Array.from(sourceText).length} / 15000 chars
              </span>
              <button
                type="submit"
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-[#1D4ED8] disabled:opacity-50 transition-colors"
              >
                <Search className="w-4 h-4" />
                {loading ? "Analyzing..." : "Analyze Request"}
              </button>
            </div>
          </form>

          {error && (
            <div role="alert" className="flex items-start gap-2.5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800 print:hidden">
              <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!analysis && !loading && !error && (
            <div className="rounded-lg border border-dashed border-[#E5E7EB] bg-white/60 p-10 text-center space-y-2 print:hidden">
              <p className="text-sm font-medium text-[#0F172A]">No analysis yet</p>
              <p className="text-xs text-[#64748B]">
                Paste a project request above or load the example request to inspect evidence-backed extraction.
              </p>
            </div>
          )}

          {analysis && (
            <section className="hidden print:block space-y-4">
              <h1 className="text-xl font-bold">Project Brief — {analysis.domain}</h1>
              {([
                ["Confirmed Commitments", ["confirmed"]],
                ["Unresolved / To Be Confirmed", ["unclear", "missing"]],
                ["Scope Exclusions", ["excluded"]],
              ] as const).map(([heading, classes]) => (
                <div key={heading}>
                  <h2 className="font-semibold">{heading}</h2>
                  <ul className="list-disc pl-5">
                    {analysis.requirements.filter((r) => classes.some((c) => c === r.classification)).map((r) => (
                      <li key={r.id} className="print:break-inside-avoid">
                        <strong>{r.title}.</strong> {r.description}
                        {(r.classification === "unclear" || r.classification === "missing") && " — To be confirmed"}
                        {" "} [{r.provenance}]
                        {r.evidence.map((span, i) => <div key={i}>Evidence: “{span.exact_quote}”</div>)}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
              <div>
                <h2 className="font-semibold">Client Questions</h2>
                <ul className="list-disc pl-5">
                  {analysis.questions.map((q) => <li key={q.id} className="print:break-inside-avoid">[{q.priority}] {q.question}</li>)}
                </ul>
              </div>
            </section>
          )}
          <AnimatePresence>
            {analysis && (
              <motion.div
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-6 print:hidden"
              >
                {/* Workspace Tabs + Export Actions */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E5E7EB] pb-3 print:hidden">
                  <div className="flex items-center gap-1.5">
                    {(["review", "brief", "checklist", "diff"] as const).map((tab) => (
                      <button
                        key={tab}
                        type="button"
                        onClick={() => setActiveTab(tab)}
                        className={`px-3 py-1.5 rounded-md text-xs font-medium capitalize transition-colors ${
                          activeTab === tab
                            ? "bg-[#2563EB] text-white"
                            : "bg-white border border-[#E5E7EB] text-[#64748B] hover:text-[#0F172A]"
                        }`}
                      >
                        {tab === "diff" ? "Revision Diff" : tab}
                      </button>
                    ))}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => copyText(formatBriefMarkdown(analysis), "Copied Brief")}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-[#E5E7EB] bg-white text-xs font-medium hover:border-[#2563EB]"
                    >
                      <Copy className="w-3 h-3" />
                      {statusMsg === "Copied Brief" ? statusMsg : "Copy Brief"}
                    </button>
                    <button
                      type="button"
                      onClick={() => copyText(formatQuestionsMarkdown(analysis.questions), "Copied Questions")}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-[#E5E7EB] bg-white text-xs font-medium hover:border-[#2563EB]"
                    >
                      <Copy className="w-3 h-3" />
                      Copy Questions
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        downloadMarkdownFile(
                          `briefready-${analysis.domain.toLowerCase().replace(/\s+/g, "-")}.md`,
                          formatBriefMarkdown(analysis)
                        )
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-[#E5E7EB] bg-white text-xs font-medium hover:border-[#2563EB]"
                    >
                      <Download className="w-3 h-3" />
                      .md
                    </button>
                    <button
                      type="button"
                      onClick={() => window.print()}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-[#E5E7EB] bg-white text-xs font-medium hover:border-[#2563EB]"
                    >
                      <Printer className="w-3 h-3" />
                      Print / PDF
                    </button>
                  </div>
                </div>

                {statusMsg && <p role="status" className="text-xs text-[#64748B] print:hidden">{statusMsg}</p>}

                {/* Print-only Header */}
                <div className="hidden print:block border-b border-[#E5E7EB] pb-4 mb-4">
                  <h1 className="text-xl font-bold text-[#0F172A]">Project Brief — {analysis.domain}</h1>
                  <p className="text-xs text-[#64748B]">Generated by BriefReady</p>
                </div>

                {activeTab === "brief" && (
                  <section className="bg-white border border-[#E5E7EB] rounded-lg p-5 space-y-4 print:border-none print:p-0">
                    <h2 className="text-sm font-semibold text-[#0F172A]">3. Structured Project Brief</h2>
                    <div className="space-y-4 text-xs">
                      <div className="print:break-inside-avoid">
                        <h3 className="font-semibold text-emerald-800 mb-1.5">Confirmed Commitments</h3>
                        {analysis.requirements.filter((r) => r.classification === "confirmed").length === 0 ? (
                          <p className="text-[#64748B] italic">To be confirmed</p>
                        ) : (
                          <ul className="list-disc pl-4 space-y-1.5">
                            {analysis.requirements
                              .filter((r) => r.classification === "confirmed")
                              .map((r) => (
                                <li key={r.id}>
                                  <span className="font-medium">{r.title}:</span> {r.description}{" "}
                                  <span className="font-mono text-[10px] text-[#64748B]">[{r.provenance}]</span>
                                </li>
                              ))}
                          </ul>
                        )}
                      </div>
                      <div className="print:break-inside-avoid">
                        <h3 className="font-semibold text-amber-800 mb-1.5">Unresolved / To Be Confirmed</h3>
                        <ul className="list-disc pl-4 space-y-1.5">
                          {analysis.requirements
                          .filter((r) => r.classification === "unclear" || r.classification === "missing")
                            .map((r) => (
                              <li key={r.id}>
                                <span className="font-medium">{r.title}:</span> To be confirmed{" "}
                                <span className="font-mono text-[10px] text-[#64748B]">[{r.provenance}]</span>
                              </li>
                            ))}
                        </ul>
                      </div>
                      <div>
                        <h3 className="font-semibold mb-1.5">Scope Exclusions</h3>
                        <ul className="list-disc pl-4 space-y-1.5">
                          {analysis.requirements.filter((r) => r.classification === "excluded").map((r) => (
                            <li key={r.id}><span className="font-medium">{r.title}:</span> {r.description} [{r.provenance}]</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </section>
                )}

                {activeTab === "checklist" && (
                  <section className="bg-white border border-[#E5E7EB] rounded-lg p-5 space-y-3">
                    <h2 className="text-sm font-semibold text-[#0F172A]">Deliverables Checklist</h2>
                    <div className="space-y-2">
                      {checklist.map((item) => (
                        <div key={item.id} className="flex items-center justify-between gap-2 text-xs border border-[#E5E7EB] rounded-md p-2.5 bg-[#FAFAFA]">
                          <label className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={item.done}
                              onChange={() =>
                                setChecklist((prev) =>
                                  prev.map((c) => (c.id === item.id ? { ...c, done: !c.done } : c))
                                )
                              }
                            />
                            <span className={item.done ? "line-through text-[#64748B]" : "text-[#0F172A]"}>
                              {item.text}
                            </span>
                          </label>
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-white border border-[#E5E7EB]">
                              {item.source === "ai" ? "AI-extracted" : "User-added"}
                            </span>
                            <button
                              type="button"
                              onClick={() => setChecklist((prev) => prev.filter((c) => c.id !== item.id))}
                              className="text-red-600 hover:underline"
                            >
                              Remove
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                    <div className="flex gap-2 pt-2">
                      <input
                        type="text"
                        value={newChecklistItem}
                        onChange={(e) => setNewChecklistItem(e.target.value)}
                        placeholder="Add deliverable item..."
                        className="flex-1 rounded-md border border-[#E5E7EB] px-2.5 py-1.5 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          if (!newChecklistItem.trim()) return;
                          setChecklist((prev) => [
                            ...prev,
                            { id: `u-${Date.now()}`, text: newChecklistItem.trim(), done: false, source: "user" },
                          ]);
                          setNewChecklistItem("");
                        }}
                        className="px-3 py-1.5 rounded-md bg-[#2563EB] text-white text-xs font-medium"
                      >
                        Add
                      </button>
                    </div>
                  </section>
                )}

                {activeTab === "diff" && (
                  <section className="bg-white border border-[#E5E7EB] rounded-lg p-5 space-y-4">
                    <div className="flex items-center justify-between">
                      <h2 className="text-sm font-semibold text-[#0F172A] flex items-center gap-1.5">
                        <GitCompare className="w-4 h-4 text-[#2563EB]" />
                        Persisted Revision Comparison
                      </h2>
                    </div>
                    {revisions.length < 2 ? (
                      <p className="text-xs text-[#64748B]">
                        {activeBriefId
                          ? "At least 2 saved revisions are required to compare changes. Edit and save a new revision to compare."
                          : "Sign in and save at least 2 revisions of a brief to compare persisted snapshots."}
                      </p>
                    ) : (
                      <div className="space-y-4">
                        <div className="grid grid-cols-2 gap-3 text-xs">
                          <div>
                              <label htmlFor="base-revision" className="block text-[11px] text-[#64748B] mb-1">Base Revision</label>
                            <select
                                id="base-revision"
                              value={revAId}
                              onChange={(e) => setRevAId(e.target.value)}
                              className="w-full rounded border border-[#E5E7EB] p-1.5 text-xs"
                            >
                              {revisions.map((r) => (
                                <option key={r.id} value={r.id}>
                                  v{r.revision_number} ({new Date(r.created_at).toLocaleString()})
                                </option>
                              ))}
                            </select>
                          </div>
                          <div>
                              <label htmlFor="target-revision" className="block text-[11px] text-[#64748B] mb-1">Target Revision</label>
                            <select
                                id="target-revision"
                              value={revBId}
                              onChange={(e) => setRevBId(e.target.value)}
                              className="w-full rounded border border-[#E5E7EB] p-1.5 text-xs"
                            >
                              {revisions.map((r) => (
                                <option key={r.id} value={r.id}>
                                  v{r.revision_number} ({new Date(r.created_at).toLocaleString()})
                                </option>
                              ))}
                            </select>
                          </div>
                        </div>
                        <div className="space-y-2 text-xs">
                          {revisionDiffs.map((d) => (
                            <div key={d.id} className="rounded-md border border-[#E5E7EB] p-3 bg-[#FAFAFA]">
                              <div className="flex items-center justify-between mb-1">
                                <span className="font-medium text-[#0F172A]">{d.title}</span>
                                <span className="font-mono text-[10px] uppercase px-1.5 py-0.5 rounded border border-[#E5E7EB] bg-white">
                                  {d.status}
                                </span>
                              </div>
                              {d.changes.length > 0 && (
                                <ul className="list-disc pl-4 text-[11px] text-[#64748B]">
                                  {d.changes.map((c, i) => (
                                    <li key={i}>{c}</li>
                                  ))}
                                </ul>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </section>
                )}

                {analysis.contradictions && analysis.contradictions.length > 0 && (
                  <section role="alert" className="rounded-lg border border-amber-300 bg-amber-50 p-4 space-y-2">
                    <h2 className="text-xs font-semibold uppercase tracking-wider text-amber-900">
                      Contradictions Detected ({analysis.contradictions.length})
                    </h2>
                    {analysis.contradictions.map((c) => (
                      <div key={c.id} className="text-xs text-amber-900 space-y-1">
                        <p className="font-medium">{c.summary}</p>
                        <p className="text-amber-800">
                          &ldquo;{c.quote_a}&rdquo; vs &ldquo;{c.quote_b}&rdquo;
                        </p>
                      </div>
                    ))}
                  </section>
                )}

                {activeTab === "review" && (
                  <>
                    <section className="bg-white border border-[#E5E7EB] rounded-lg p-5 space-y-2">
                      <div className="flex items-center justify-between">
                        <h2 className="text-xs font-medium uppercase tracking-wider text-[#64748B]">
                          Preserved Source Text
                        </h2>
                        {activeSpan && (
                          <span className="text-xs font-mono text-[#2563EB]">
                            Highlight: [{activeSpan.start_offset}, {activeSpan.end_offset}]
                          </span>
                        )}
                      </div>
                      <div className="rounded-md bg-[#FAFAFA] border border-[#E5E7EB] p-3.5">
                        {renderHighlightedSource()}
                      </div>
                    </section>

                    <section className="space-y-3">
                      <h2 className="text-xs font-medium uppercase tracking-wider text-[#64748B]">
                        2. Extracted Requirements ({analysis.requirements.length})
                      </h2>
                      <div className="space-y-2.5">
                        {analysis.requirements.map((req) => {
                          const isSelected = selectedReq?.id === req.id;
                          return (
                            <button
                              key={req.id}
                              type="button"
                              onClick={() => {
                                setSelectedReq(req);
                                setActiveSpan(req.evidence?.[0] ?? null);
                              }}
                              className={`w-full text-left rounded-lg border p-4 transition-colors ${
                                isSelected
                                  ? "bg-white border-[#2563EB] ring-1 ring-[#2563EB]/20"
                                  : "bg-white border-[#E5E7EB] hover:border-[#64748B]/40"
                              }`}
                            >
                              <div className="flex items-center justify-between gap-2 mb-1.5">
                                <span className="font-medium text-sm text-[#0F172A]">{req.title}</span>
                                <span className={`text-xs px-2 py-0.5 rounded-full border font-medium capitalize ${badgeStyle(req.classification)}`}>
                                  {req.classification}
                                </span>
                              </div>
                              <p className="text-xs text-[#64748B] leading-relaxed">{req.description}</p>
                            </button>
                          );
                        })}
                      </div>
                    </section>
                  </>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </main>

      {/* Right Inspector (hidden in print) */}
      <aside className="w-full lg:w-80 border-t lg:border-t-0 lg:border-l border-[#E5E7EB] bg-white p-5 space-y-6 print:hidden">
        <div>
          <h2 className="text-xs font-medium uppercase tracking-wider text-[#64748B] mb-3">
            Evidence Inspector
          </h2>
          {selectedReq ? (
            <div className="space-y-3 text-sm">
              <div className="font-medium text-[#0F172A]">{selectedReq.title}</div>
              <div className="flex items-center justify-between text-xs font-mono text-[#64748B]">
                <span>Status: {selectedReq.validation_status}</span>
                <span className="px-1.5 py-0.5 rounded bg-[#FAFAFA] border border-[#E5E7EB]">
                  {selectedReq.provenance}
                </span>
              </div>
              <div className="space-y-2 pt-1">
                <label htmlFor="requirement-description" className="block text-[11px] font-medium uppercase tracking-wider text-[#64748B]">
                  Editable Description
                </label>
                <textarea
                  id="requirement-description"
                  rows={3}
                  value={selectedReq.description}
                  onChange={(e) =>
                    updateRequirement(selectedReq.id, {
                      description: e.target.value,
                      provenance: "user_edited",
                    })
                  }
                  className="w-full rounded-md border border-[#E5E7EB] bg-[#FAFAFA] p-2 text-xs text-[#0F172A] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
                />
                <button
                  type="button"
                  onClick={() =>
                    updateRequirement(selectedReq.id, {
                      provenance: "user_approved",
                    })
                  }
                  className="inline-flex items-center gap-1.5 rounded-md border border-emerald-300 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-800 hover:bg-emerald-100 transition-colors"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  Approve Requirement
                </button>
              </div>
              {selectedReq.evidence.length > 0 ? (
                <div className="space-y-2">
                  {selectedReq.evidence.map((span, idx) => (
                    <button
                      key={`${span.start_offset}-${idx}`}
                      type="button"
                      onClick={() => setActiveSpan(span)}
                      className="w-full text-left rounded-md border border-[#E5E7EB] bg-[#FAFAFA] p-2.5 text-xs hover:border-[#2563EB] transition-colors"
                    >
                      <div className="font-medium text-[#0F172A] mb-1">
                        &ldquo;{span.exact_quote}&rdquo;
                      </div>
                      <div className="font-mono text-[11px] text-[#64748B]">
                        Offsets: {span.start_offset}–{span.end_offset}
                        {span.is_ambiguous ? ` (Ambiguous: ${span.match_count} matches)` : ""}
                      </div>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#64748B] italic">
                  No supporting phrase — not stated in the original request.
                </p>
              )}
            </div>
          ) : (
            <p className="text-xs text-[#64748B]">
              Select a requirement to inspect its verified source quotation.
            </p>
          )}
        </div>

        {analysis && analysis.questions.length > 0 && (
          <div className="pt-4 border-t border-[#E5E7EB]">
            <h2 className="text-xs font-medium uppercase tracking-wider text-[#64748B] mb-3 flex items-center gap-1.5">
              <HelpCircle className="w-3.5 h-3.5" />
              Client Questions ({analysis.questions.length})
            </h2>
            <div className="space-y-2.5">
              {analysis.questions.map((q) => (
                <div key={q.id} className="rounded-md border border-[#E5E7EB] bg-[#FAFAFA] p-3 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-mono font-semibold text-[#2563EB]">
                      {q.priority}
                    </span>
                  </div>
                  <p className="text-xs font-medium text-[#0F172A]">{q.question}</p>
                  <p className="text-[11px] text-[#64748B]">{q.why_it_matters}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </aside>
    </div>
  );
}
