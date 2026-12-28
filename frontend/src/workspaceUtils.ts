import type { Role, State, VisitCase } from "./models.js";

export const ROLE_LABELS: Record<Role, string> = {
  coordinator: "Care coordinator",
  fulfillment: "Fulfillment manager",
  nurse: "Field nurse",
  patient: "Patient",
};

export const STATUS_LABELS: Record<string, string> = {
  new: "To triage", blocked: "Blocked", review_required: "Needs review",
  awaiting_patient: "Awaiting patient", scheduled: "Scheduled", completed: "Completed",
  delivered: "Delivered", delayed: "Delayed", in_transit: "In transit",
  within_policy: "Within policy", excursion: "Excursion", unknown: "Unknown",
  clear: "Released", hold: "On hold", verified: "Verified", pending: "Pending",
  pass: "Pass", waiting: "Waiting",
};

export const SLOT_LABELS = { morning: "10:00–12:00", afternoon: "13:00–15:00", late: "15:00–17:00" };

export const BLOCKER_LABELS: Record<string, string> = {
  DELIVERY_NOT_READY: "Delivery not ready",
  TEMPERATURE_EXCEPTION: "Temperature signal outside policy or unknown",
  QUALITY_NOT_RELEASED: "Quality disposition not released",
  AUTHORIZATION_PENDING: "Service authorization pending",
  NO_ELIGIBLE_NURSE: "No eligible nurse for this window",
  COORDINATOR_REJECTED: "Coordinator rejected proposal",
};

export const isStaff = (role: Role) => role === "coordinator" || role === "fulfillment";
export const canPlan = (state: State) => ["new", "blocked", "review_required"].includes(state);
export const isActive = (state: State) => state === "awaiting_patient" || state === "scheduled";
export const statusLabel = (value: string) => STATUS_LABELS[value] || value.replaceAll("_", " ");
export const humanize = (value: string) => value.replaceAll("_", " ").replaceAll(":", " / ").toLowerCase();
export function statusKind(value: string): "success" | "warning" | "info" | "neutral" {
  if (["scheduled", "completed", "delivered", "within_policy", "clear", "verified", "pass"].includes(value)) return "success";
  if (["blocked", "delayed", "excursion", "unknown", "hold", "pending"].includes(value)) return "warning";
  if (["review_required", "awaiting_patient", "in_transit", "waiting"].includes(value)) return "info";
  return "neutral";
}
export function counts(cases: VisitCase[]) {
  return {
    total: cases.length,
    blocked: cases.filter(c => c.state === "blocked").length,
    review: cases.filter(c => ["new", "review_required", "awaiting_patient"].includes(c.state)).length,
    scheduled: cases.filter(c => ["scheduled", "completed"].includes(c.state)).length,
  };
}
export const errorMessage = (error: unknown) => error instanceof Error ? error.message : "Unexpected error.";
