import assert from "node:assert/strict";
import test from "node:test";
import { canPlan, counts, isActive, isStaff, statusKind } from "./.generated/workspaceUtils.js";

test("only draft and blocked states can be planned", () => {
  for (const state of ["new", "blocked", "review_required"]) assert.equal(canPlan(state), true);
  for (const state of ["awaiting_patient", "scheduled", "completed"]) assert.equal(canPlan(state), false);
});
test("active states and staff scope", () => {
  assert.equal(isActive("scheduled"), true);
  assert.equal(isActive("blocked"), false);
  assert.equal(isStaff("patient"), false);
  assert.equal(isStaff("fulfillment"), true);
});
test("metrics reflect visible case state only", () => {
  assert.deepEqual(counts([{ state: "new" }, { state: "blocked" }, { state: "scheduled" }]), { total: 3, review: 1, blocked: 1, scheduled: 1 });
});
test("status semantics", () => {
  assert.equal(statusKind("excursion"), "warning");
  assert.equal(statusKind("scheduled"), "success");
});
