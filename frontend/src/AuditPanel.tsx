import type { Audit } from "./models";
import { Empty, Panel } from "./ui/components";
import { humanize } from "./workspaceUtils";

export function AuditList({ audit }: { audit: Audit[] }) {
  return audit.length ? <div className="audit-list">{audit.map(row => <details key={row.id} className="audit-row">
    <summary><span><b>{humanize(row.outcome)}</b><small>{row.actor_role} · {row.action} · revision {row.version}</small></span>
      <time dateTime={row.occurred_at}>{new Date(row.occurred_at).toLocaleTimeString()}</time></summary>
    <pre className="evidence">{JSON.stringify(row.detail, null, 2)}</pre>
  </details>)}</div> : <Empty>No audit events recorded.</Empty>;
}

export function AuditPanel({ audit, caseId }: { audit: Audit[]; caseId?: string }) {
  return <Panel title="Audit history" subtitle={caseId ? `Evidence for ${caseId}` : "Select a visit first"}><AuditList audit={audit}/></Panel>;
}
