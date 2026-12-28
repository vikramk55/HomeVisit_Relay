import type { Advice, Candidate, VisitCase } from "./models";
import { Alert, Button, Status } from "./ui/components";
import { humanize } from "./workspaceUtils";

export function AgentTracePanel({ item, advice, pending, requestAdvice }: {
  item: VisitCase; advice?: Advice; pending: boolean; requestAdvice: () => Promise<void>;
}) {
  const eligible = item.state === "blocked" || item.state === "review_required";
  return <div className="detail-section">
    <div className="section-heading"><h3>Agent execution evidence</h3>
      {eligible && <Button variant="light" disabled={pending} onClick={() => void requestAdvice()}>{pending ? "Working…" : "Generate AI priority"}</Button>}
    </div>
    {advice && advice.version === item.version && <Alert kind={advice.fallback ? "warning" : "info"}>
      <b>{humanize(advice.action)}</b> — {advice.rationale}
      <div className="advice-meta">Provider: {advice.provider} · {advice.duration_ms} ms{advice.fallback && " · local fallback (model unavailable or invalid)"}</div>
    </Alert>}
    {item.trace?.length ? <div className="trace-list">{item.trace.map(trace => <details key={trace.agent} className="trace-row">
      <summary><span><b>{trace.agent}</b><small>{trace.tool}</small></span><Status value={trace.outcome}/></summary>
      {Array.isArray(trace.evidence.candidates) ? <div className="table-wrap"><table><thead><tr><th>Nurse</th><th>Eligibility</th><th>Evidence</th></tr></thead>
        <tbody>{(trace.evidence.candidates as Candidate[]).map(c => <tr key={c.nurse_id}><td>{c.name}</td><td><Status value={c.eligible ? "pass" : "hold"}/></td><td>{c.reasons.join("; ") || "All constraints satisfied"}</td></tr>)}</tbody>
      </table></div> : <pre className="evidence">{JSON.stringify(trace.evidence, null, 2)}</pre>}
    </details>)}</div> : <p className="muted">Run planning to inspect each tool's output.</p>}
  </div>;
}
