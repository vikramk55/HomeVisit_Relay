export type Role = "coordinator" | "fulfillment" | "nurse" | "patient";
export type State = "new" | "blocked" | "review_required" | "awaiting_patient" | "scheduled" | "completed";
export type Slot = "morning" | "afternoon" | "late";
export type Action = "plan" | "approve" | "reject" | "delivery" | "temperature" | "quality" | "authorization" | "confirm" | "reschedule" | "complete" | "flag";
export type Principal = { id: string; role: Role; scope: string | null; display_name: string };
export type Config = {
  auth_mode: "demo" | "oidc";
  agent_provider: "mock" | "ollama";
  oidc: { authority: string; client_id: string; scope: string } | null;
};
export type Proposal = { nurse_id: string; nurse_name: string; slot: Slot };
export type Notice = { audience: Role; message: string };
export type Candidate = { nurse_id: string; name: string; eligible: boolean; reasons: string[] };
export type Trace = { agent: string; tool: string; outcome: "pass" | "hold" | "waiting"; evidence: Record<string, unknown> };
export type VisitCase = {
  id: string; patient: string; region: string; title: string;
  delivery: string; temperature?: string; quality?: string; authorization?: string;
  slot: Slot; state: State; version: number; proposal: Proposal | null;
  approved?: boolean; patient_confirmed: boolean; blockers?: string[];
  trace?: Trace[]; messages: Notice[];
};
export type Nurse = { id: string; name: string; region: string; verified: boolean; slots: Slot[] };
export type Audit = { id: string; occurred_at: string; actor_role: Role; action: string; outcome: string; version: number; detail: Record<string, unknown> };
export type Advice = { action: string; rationale: string; provider: "mock" | "ollama"; fallback: boolean; duration_ms: number; version: number; reason: string | null };
export type Command = { action: Action; value: string | null; expected_version: number; idempotency_key: string };
export type CommandResult = { case: VisitCase | null; outcome: string; replayed: boolean };
