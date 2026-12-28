import type { Action, Advice, Audit, Role, VisitCase } from "./models";
import { AgentTracePanel } from "./AgentTracePanel";
import { AuditList } from "./AuditPanel";
import { CaseActions } from "./CaseActions";
import { Alert, Empty, Panel, Status } from "./ui/components";
import { BLOCKER_LABELS, isStaff, SLOT_LABELS } from "./workspaceUtils";

function Progress({ item }: { item: VisitCase }) {
  const phase = {new: 0, blocked: 0, review_required: 1, awaiting_patient: 2, scheduled: 3, completed: 4}[item.state];
  return <ol className="progress" aria-label="Workflow progress">
    {["Triage", "Review", "Patient", "Scheduled", "Complete"].map((label, i) => <li key={label} className={i < phase ? "done" : i === phase ? "current" : ""} aria-current={i === phase ? "step" : undefined}>
      <span>{i < phase ? "✓" : i + 1}</span>{label}
    </li>)}
  </ol>;
}

export function CaseDetails({ item, role, pending, run, advice, audit, requestAdvice }: {
  item?: VisitCase; role: Role; pending: boolean; run: (action: Action, value?: string | null) => Promise<void>;
  advice?: Advice; audit: Audit[]; requestAdvice: () => Promise<void>;
}) {
  if (!item) return <Panel title="Visit detail"><Empty>Select an available visit.</Empty></Panel>;
  const staff = isStaff(role);
  return <Panel title={item.title} subtitle={`${item.id} · ${item.patient} · ${item.region} · Rev ${item.version}`} extra={<Status value={item.state}/>} className="detail-panel">
    <div className="detail-section"><h3>Visit progress</h3><Progress item={item}/>
      {item.proposal && <div className="assignment"><div><small>{item.state === "review_required" ? "Proposed assignment" : "Visit assignment"}</small>
        <b>{item.proposal.nurse_name}</b></div><span>{SLOT_LABELS[item.proposal.slot]}</span></div>}
    </div>
    <div className="detail-section"><h3>Operational readiness</h3><div className="gates">
      {([["Delivery", item.delivery], ["Temperature signal", item.temperature], ["Quality", item.quality], ["Authorization", item.authorization]] as const)
        .map(([label, value]) => value ? <div key={label}><small>{label}</small><Status value={value}/></div> : null)}
    </div>
    {!!item.blockers?.length && <Alert kind="warning"><b>Action required</b><ul>{item.blockers.map(reason => <li key={reason}>{BLOCKER_LABELS[reason] || reason}</li>)}</ul></Alert>}
    </div>
    <div className="detail-section"><h3>{role === "fulfillment" ? "Source events" : "Next action"}</h3>
      <CaseActions key={item.id + ":" + item.version} item={item} role={role} pending={pending} run={run}/>
    </div>
    {staff && <AgentTracePanel item={item} advice={advice} pending={pending} requestAdvice={requestAdvice}/>}
    <div className="detail-section"><div className="section-heading"><h3>Notifications</h3><small>Local records only</small></div>
      {item.messages.length ? <div className="notices">{[...item.messages].reverse().map((notice, i) => <div key={i}><small>{notice.audience}</small><p>{notice.message}</p></div>)}</div> : <p className="muted">No notifications recorded.</p>}
    </div>
    {staff && <div className="detail-section"><h3>Recent audit history</h3><AuditList audit={audit.slice(0, 5)}/></div>}
  </Panel>;
}
