import type { Nurse } from "./models";
import { Panel, Status } from "./ui/components";
import { SLOT_LABELS } from "./workspaceUtils";

export function RosterPanel({ roster }: { roster: Nurse[] }) {
  return <Panel title="Field nurse roster" subtitle="Fictional credential and availability signals">
    <div className="table-wrap"><table><thead><tr><th>Nurse</th><th>Region</th><th>Credential</th><th>Available windows</th></tr></thead>
      <tbody>{roster.map(nurse => <tr key={nurse.id}><td><b>{nurse.name}</b><small>{nurse.id}</small></td><td>{nurse.region}</td>
        <td><Status value={nurse.verified ? "verified" : "pending"}/></td><td>{nurse.slots.map(slot => SLOT_LABELS[slot]).join(" · ")}</td></tr>)}</tbody>
    </table></div>
  </Panel>;
}
