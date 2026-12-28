import type { AnalysisResponse, ClientQuestion } from "@/types/analysis";

export function formatBriefMarkdown(analysis: AnalysisResponse): string {
  const evidenceText = (r: AnalysisResponse["requirements"][number]) =>
    r.evidence.map((span) => ` — Evidence: "${span.exact_quote}" [${span.start_offset}–${span.end_offset}]`).join("");
  const excluded = analysis.requirements.filter((r) =>
    r.classification === "excluded" || (r.notes || "").includes("Explicitly excluded")
  );
  const confirmed = analysis.requirements.filter((r) =>
    r.classification === "confirmed" && !excluded.includes(r)
  );
  const unresolved = analysis.requirements.filter((r) =>
    (r.classification === "unclear" || r.classification === "missing") && !excluded.includes(r)
  );

  const lines: string[] = [
    `# Project Brief — ${analysis.domain}`,
    "",
    "## Confirmed Commitments",
    ...(confirmed.length > 0
      ? confirmed.map((r) => {
          return `- **${r.title}** (\`${r.provenance}\`): ${r.description}${evidenceText(r)}`;
        })
      : ["- *To be confirmed*"]),
    "",
    "## Unresolved / To Be Confirmed",
    ...(unresolved.length > 0
      ? unresolved.map(
          (r) =>
            `- **${r.title}** (\`${r.classification}\`, \`${r.provenance}\`): ${r.description} — *To be confirmed*${evidenceText(r)}`
        )
      : ["- None"]),
    "",
    "## Scope Exclusions",
    ...(excluded.length > 0
      ? excluded.map((r) => `- **${r.title}** (\`${r.provenance}\`): ${r.description}${evidenceText(r)}`)
      : ["- None stated"]),
    "",
    "## Prioritised Client Questions",
    ...(analysis.questions.length > 0
      ? analysis.questions.map((q) => `- **[${q.priority}]** ${q.question} — *${q.why_it_matters}*`)
      : ["- None"]),
  ];

  return lines.join("\n");
}

export function formatQuestionsMarkdown(questions: ClientQuestion[]): string {
  if (questions.length === 0) return "No client questions.";
  return questions
    .map((q) => `- [${q.priority}] ${q.question} (${q.why_it_matters})`)
    .join("\n");
}

export function downloadMarkdownFile(filename: string, content: string): void {
  const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
