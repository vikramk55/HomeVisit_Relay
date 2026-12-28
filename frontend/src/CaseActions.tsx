import { useState } from "react";
import type { Action, Role, VisitCase } from "./models";
import { Button, Dialog } from "./ui/components";
import { canPlan, isActive, SLOT_LABELS, statusLabel } from "./workspaceUtils";

type Props = { item: VisitCase; role: Role; pending: boolean; run: (action: Action, value?: string | null) => Promise<void> };

const EVENT_FIELDS = [
  ["delivery", "Delivery", ["delivered", "in_transit", "delayed"]],
  ["temperature", "Temperature signal", ["within_policy", "excursion", "unknown"]],
  ["quality", "Quality disposition", ["clear", "hold", "unknown"]],
  ["authorization", "Authorization", ["verified", "pending"]],
] as const;

function EventField({ action, label, values, current, pending, run }: {
  action: Action; label: string; values: readonly string[]; current: string; pending: boolean; run: Props["run"];
}) {
  const [value, setValue] = useState(current);
  return <div className="event-field">
    <label htmlFor={action}>{label}</label>
    <select id={action} value={value} disabled={pending} onChange={event => setValue(event.target.value)}>
      {values.map(option => <option key={option} value={option}>{statusLabel(option)}</option>)}
    </select>
    <Button variant="light" disabled={pending || value === current} onClick={() => void run(action, value)}>Apply</Button>
  </div>;
}

function CoordinatorActions({ item, pending, run }: Props) {
  const [reject, setReject] = useState(false);
  const [reason, setReason] = useState("");
  return <>
    <div className="action-bar">
      {canPlan(item.state) && <Button disabled={pending} variant={item.state === "review_required" ? "light" : "primary"} onClick={() => void run("plan")}>{item.state === "new" ? "Run agent workflow" : "Re-evaluate plan"}</Button>}
      {item.state === "review_required" && <>
        <Button disabled={pending} onClick={() => void run("approve")}>Approve proposal</Button>
        <Button variant="danger" disabled={pending} onClick={() => setReject(true)}>Reject</Button>
      </>}
      {!canPlan(item.state) && <span className="muted">No coordinator action required at this stage.</span>}
    </div>
    {reject && <Dialog title="Reject proposed visit" pending={pending} onClose={() => setReject(false)}>
      <label htmlFor="reject-reason">Review reason</label>
      <textarea id="reject-reason" maxLength={250} value={reason} onChange={e => setReason(e.target.value)}/>
      <div className="action-bar"><Button variant="light" onClick={() => setReject(false)}>Cancel</Button>
        <Button variant="danger" disabled={pending || !reason.trim()} onClick={() => { setReject(false); void run("reject", reason); }}>Reject proposal</Button></div>
    </Dialog>}
  </>;
}

function PatientActions({ item, pending, run }: Props) {
  const options = Object.keys(SLOT_LABELS).filter(slot => slot !== item.slot) as Array<keyof typeof SLOT_LABELS>;
  const [slot, setSlot] = useState(options[0]);
  if (!isActive(item.state)) return <p className="muted">You will see an appointment after the coordinator reviews readiness.</p>;
  return <div className="action-bar">
    {item.state === "awaiting_patient" && <Button disabled={pending} onClick={() => void run("confirm")}>Confirm visit</Button>}
    <label htmlFor="new-slot">New window</label><select id="new-slot" value={slot} onChange={event => setSlot(event.target.value as typeof slot)} disabled={pending}>
      {options.map(option => <option key={option} value={option}>{SLOT_LABELS[option]}</option>)}
    </select><Button variant="light" disabled={pending} onClick={() => void run("reschedule", slot)}>Request reschedule</Button>
  </div>;
}

export function CaseActions(props: Props) {
  const { role, item, pending, run } = props;
  if (role === "coordinator") return <CoordinatorActions {...props}/>;
  if (role === "patient") return <PatientActions {...props}/>;
  if (role === "fulfillment") {
    if (item.state === "completed") return <p className="muted">Completed visits are immutable.</p>;
    return <div className="events"><p className="muted">Simulate a verified source event. Changes withdraw prior confirmations and re-plan.</p>
      {EVENT_FIELDS.map(([action, label, values]) => <EventField key={action + item.version} action={action} label={label} values={values} current={item[action] || ""} pending={pending} run={run}/>)}
    </div>;
  }
  return item.state === "scheduled" ? <div className="action-bar">
    <Button disabled={pending} onClick={() => void run("complete")}>Mark visit complete</Button>
    <Button variant="danger" disabled={pending} onClick={() => void run("flag")}>Flag operational exception</Button>
  </div> : <p className="muted">Only confirmed visits can be completed or flagged.</p>;
}
