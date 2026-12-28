import type { Config, Role } from "./models";
import { Alert, Button } from "./ui/components";
import { ROLE_LABELS } from "./workspaceUtils";

const PROFILE: Record<Role, [string, string]> = {
  coordinator: ["Alex Morgan", "Review readiness, assignments and exceptions"],
  fulfillment: ["Taylor Reed", "Record supply and source status updates"],
  nurse: ["Maya Chen", "Manage assigned home visits"],
  patient: ["Patient A", "Confirm or reschedule your visit"],
};

export function Login({ config, pending, error, onSignIn }: {
  config?: Config; pending: boolean; error: string; onSignIn: (role?: Role) => void;
}) {
  return <main className="login-page">
    <div className="login-aside"><div className="login-mark">HR</div><h1>HomeVisit Relay</h1>
      <p>Coordinate supply readiness and home visits with clear human accountability.</p>
      <div className="login-flow"><span>Readiness</span><b>→</b><span>Review</span><b>→</b><span>Visit</span></div>
      <small>Operational coordination · Synthetic portfolio application</small>
    </div>
    <section className="login-content">
      <div><h2>{config?.auth_mode === "demo" ? "Choose a workspace" : "Sign in"}</h2>
        <p>{config?.auth_mode === "demo" ? "Select a fictional persona to demonstrate the workflow." : "Authenticate through the configured identity provider."}</p></div>
      {error && <Alert kind="error">{error}</Alert>}
      {config?.auth_mode === "demo" ? <div className="persona-grid">
        {(Object.keys(PROFILE) as Role[]).map(role => <button key={role} disabled={pending} className="persona" onClick={() => onSignIn(role)}>
          <span className="persona-icon">{ROLE_LABELS[role].split(" ").map(part => part[0]).join("").toUpperCase()}</span>
          <span><strong>{ROLE_LABELS[role]}</strong><small>{PROFILE[role][0]}</small><p>{PROFILE[role][1]}</p></span><span aria-hidden="true">›</span>
        </button>)}
      </div> : <Button disabled={pending || !config} onClick={() => onSignIn()}>{pending ? "Connecting…" : "Sign in with SSO"}</Button>}
      <div className="login-note">Local demo login is only available in local mode. No clinical decisions or real patient data.</div>
    </section>
  </main>;
}
