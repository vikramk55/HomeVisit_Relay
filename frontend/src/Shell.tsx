import { useState } from "react";
import type { ApiClient } from "./api";
import type { Config, Principal } from "./models";
import { CasesPanel } from "./CasesPanel";
import { CaseDetails } from "./CaseDetails";
import { RosterPanel } from "./RosterPanel";
import { AuditPanel } from "./AuditPanel";
import { Alert, Button, Dialog } from "./ui/components";
import { useWorkspace } from "./useWorkspace";
import { counts, isStaff, ROLE_LABELS } from "./workspaceUtils";

type Section = "queue" | "roster" | "audit";

export function Shell({ user, api, config, onLogout }: {
  user: Principal; api: ApiClient; config: Config; onLogout: () => void;
}) {
  const [section, setSection] = useState<Section>("queue");
  const [showReset, setShowReset] = useState(false);
  const workspace = useWorkspace(api, user);
  const summary = counts(workspace.cases);
  const busy = workspace.pending || workspace.loading;
  const navigation: Array<[Section, string, string]> = [["queue", "▦", user.role === "patient" ? "My visit" : "Visit queue"]];
  if (user.role === "coordinator") navigation.push(["roster", "◉", "Nurse roster"]);
  if (isStaff(user.role)) navigation.push(["audit", "≡", "Audit history"]);
  return <div className="app-shell">
    <header className="topbar">
      <div className="brand-lockup"><span className="brand-mini">HR</span><div><strong>HomeVisit Relay</strong><small>Care operations</small></div></div>
      <div className="topbar-right"><span className="provider-label"><i/> {config.agent_provider === "mock" ? "Mock agent" : "Local Ollama"}</span>
        <span className="role-pill">{ROLE_LABELS[user.role]}</span><div className="avatar">{user.display_name.split(" ").map(part => part[0]).slice(0, 2).join("")}</div>
        <span className="user-name">{user.display_name}</span><Button variant="light" disabled={busy} onClick={onLogout}>{config.auth_mode === "demo" ? "Switch persona" : "Sign out"}</Button></div>
    </header>
    <div className="shell-body">
      <aside className="sidebar"><div className="nav-caption">Workspace</div>
        {navigation.map(([key, icon, label]) => <button type="button" key={key} className={`nav-link ${section === key ? "active" : ""}`} disabled={busy} onClick={() => setSection(key)}><span aria-hidden="true">{icon}</span>{label}</button>)}
        <div className="sidebar-bottom"><div className="demo-note">Synthetic service day<br/><small>No clinical use</small></div>
          {config.auth_mode === "demo" && user.role === "coordinator" && <Button variant="light" disabled={busy} onClick={() => setShowReset(true)}>Reset demo</Button>}
        </div>
      </aside>
      <main className="workspace">
        <div className="workspace-heading"><div><div className="breadcrumb">Operations / {ROLE_LABELS[user.role]}</div><h1>{section === "queue" ? (user.role === "patient" ? "My home visit" : "Visit coordination") : section === "roster" ? "Nurse roster" : "Audit history"}</h1></div><Button variant="light" disabled={busy} onClick={workspace.reload}>↻ Refresh</Button></div>
        {workspace.error && <Alert kind="error">{workspace.error}</Alert>}{workspace.message && <Alert kind="success">{workspace.message}</Alert>}
        {section === "queue" && <>
          <div className="metrics">{[["Visible cases", summary.total], ["Blocked", summary.blocked], ["Awaiting action", summary.review], ["Scheduled / done", summary.scheduled]].map(([label, count]) => <div className="metric" key={label}><span>{label}</span><b>{count}</b></div>)}</div>
          <div className="workspace-grid"><CasesPanel cases={workspace.cases} selected={workspace.selected} onSelect={workspace.setSelected} loading={workspace.loading} pending={busy}/>
            <CaseDetails item={workspace.current} role={user.role} pending={busy} run={workspace.run} advice={workspace.advice} audit={workspace.audit} requestAdvice={workspace.requestAdvice}/>
          </div>
        </>}
        {section === "roster" && <RosterPanel roster={workspace.roster}/>}
        {section === "audit" && <><div className="audit-select"><label htmlFor="audit-case">Audit case</label><select id="audit-case" value={workspace.selected} onChange={e => workspace.setSelected(e.target.value)}>{workspace.cases.map(item => <option key={item.id}>{item.id}</option>)}</select></div><AuditPanel audit={workspace.audit} caseId={workspace.selected}/></>}
        <footer>HomeVisit Relay · Operational workflow demonstration · Synthetic data</footer>
      </main>
    </div>
    {showReset && <Dialog title="Reset synthetic workspace?" pending={busy} onClose={() => setShowReset(false)}><p>All fictional case changes and audit history will be removed.</p><div className="action-bar"><Button variant="light" onClick={() => setShowReset(false)}>Cancel</Button><Button variant="danger" onClick={() => {setShowReset(false); void workspace.reset();}}>Reset data</Button></div></Dialog>}
  </div>;
}
