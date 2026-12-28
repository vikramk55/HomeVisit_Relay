import type { VisitCase } from "./models";
import { Button, Empty, Panel, Status } from "./ui/components";
import { SLOT_LABELS } from "./workspaceUtils";

export function CasesPanel({ cases, selected, onSelect, loading, pending }: {
  cases: VisitCase[]; selected: string; onSelect: (id: string) => void; loading: boolean; pending: boolean;
}) {
  return <Panel title="Visit queue" subtitle={`${cases.length} visible cases`} className="queue-panel">
    {loading && !cases.length ? <Empty>Loading cases…</Empty> : cases.length === 0 ? <Empty>No visits assigned to this workspace.</Empty> :
      <div className="table-wrap"><table><thead><tr><th>Case / patient</th><th>Window</th><th>Status</th></tr></thead>
        <tbody>{cases.map(item => <tr key={item.id} className={item.id === selected ? "selected" : ""}>
          <td><Button variant="ghost" className="case-select" disabled={pending} onClick={() => onSelect(item.id)} aria-pressed={selected === item.id}>
            <span><b>{item.id}</b><small>{item.patient} · {item.region}</small><span className="case-title">{item.title}</span></span>
          </Button></td>
          <td>{SLOT_LABELS[item.slot]}</td><td><Status value={item.state}/></td>
        </tr>)}</tbody></table></div>}
  </Panel>;
}
