export type Classification = "confirmed" | "unclear" | "missing" | "excluded";

export type RequirementCategory =
  | "deliverables"
  | "features"
  | "constraints"
  | "timeline"
  | "responsibilities"
  | "budget"
  | "acceptance_criteria";

export type QuestionPriority = "P0" | "P1" | "P2";
export type Provenance = "ai_generated" | "user_edited" | "user_approved";

export interface ContradictionFlag {
  id: string;
  requirement_a_id: string;
  requirement_b_id: string;
  summary: string;
  quote_a: string;
  quote_b: string;
}

export interface EvidenceSpan {
  source_id: string;
  start_offset: number;
  end_offset: number;
  exact_quote: string;
  is_ambiguous: boolean;
  match_count: number;
}

export interface RequirementItem {
  id: string;
  title: string;
  description: string;
  category: RequirementCategory;
  classification: Classification;
  evidence: EvidenceSpan[];
  validation_status: "verified" | "ambiguous" | "missing_no_quote" | "rejected";
  provenance: Provenance;
  notes?: string | null;
}

export interface ClientQuestion {
  id: string;
  question: string;
  why_it_matters: string;
  priority: QuestionPriority;
  linked_requirement_id?: string | null;
}

export interface AnalysisResponse {
  analysis_id: string;
  processing_status: "pending" | "processing" | "completed" | "failed";
  domain: string;
  source_hash: string;
  source_text: string;
  requirements: RequirementItem[];
  questions: ClientQuestion[];
  contradictions: ContradictionFlag[];
  is_guest: boolean;
  error_message?: string | null;
}
