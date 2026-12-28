import type { RequirementItem } from "@/types/analysis";

export interface BriefRevisionRecord {
  id: string;
  brief_id: string;
  revision_number: number;
  snapshot: {
    title?: string;
    domain?: string;
    status?: string;
    brief_content?: {
      requirements?: RequirementItem[];
    };
  };
  changed_fields: string[];
  provenance: string;
  created_by: string;
  created_at: string;
}

export interface RequirementDiffItem {
  id: string;
  title: string;
  status: "added" | "removed" | "modified" | "unchanged";
  before?: RequirementItem;
  after?: RequirementItem;
  changes: string[];
}

export function computeRevisionDiff(
  revA: BriefRevisionRecord,
  revB: BriefRevisionRecord
): RequirementDiffItem[] {
  const reqsA = revA.snapshot?.brief_content?.requirements ?? [];
  const reqsB = revB.snapshot?.brief_content?.requirements ?? [];

  const mapA = new Map(reqsA.map((r) => [r.id, r]));
  const mapB = new Map(reqsB.map((r) => [r.id, r]));
  const allIds = Array.from(new Set([...mapA.keys(), ...mapB.keys()]));

  const diffs: RequirementDiffItem[] = [];
  for (const id of allIds) {
    const a = mapA.get(id);
    const b = mapB.get(id);
    if (!a && b) {
      diffs.push({ id, title: b.title, status: "added", after: b, changes: ["Added requirement"] });
    } else if (a && !b) {
      diffs.push({ id, title: a.title, status: "removed", before: a, changes: ["Removed requirement"] });
    } else if (a && b) {
      const changes: string[] = [];
      if (a.title !== b.title) changes.push(`Title: "${a.title}" -> "${b.title}"`);
      if (a.description !== b.description) changes.push("Description modified");
      if (a.classification !== b.classification) {
        changes.push(`Classification: ${a.classification} -> ${b.classification}`);
      }
      if (a.provenance !== b.provenance) {
        changes.push(`Provenance: ${a.provenance} -> ${b.provenance}`);
      }
      diffs.push({
        id,
        title: b.title,
        status: changes.length > 0 ? "modified" : "unchanged",
        before: a,
        after: b,
        changes,
      });
    }
  }
  return diffs;
}
