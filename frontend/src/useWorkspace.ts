import { useCallback, useEffect, useState } from "react";
import type { ApiClient } from "./api";
import type { Action, Advice, Audit, Nurse, Principal, VisitCase } from "./models";
import { errorMessage, humanize, isStaff } from "./workspaceUtils";

export function useWorkspace(api: ApiClient, user: Principal) {
  const [cases, setCases] = useState<VisitCase[]>([]);
  const [roster, setRoster] = useState<Nurse[]>([]);
  const [selected, setSelected] = useState("HV-101");
  const [audit, setAudit] = useState<Audit[]>([]);
  const [advice, setAdvice] = useState<Advice>();
  const [pending, setPending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [revision, setRevision] = useState(0);
  const current = cases.find(item => item.id === selected);
  const reload = useCallback(() => setRevision(value => value + 1), []);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    Promise.all([
      api.cases(controller.signal),
      user.role === "coordinator" ? api.roster(controller.signal) : Promise.resolve([]),
    ]).then(([records, nurses]) => {
      if (controller.signal.aborted) return;
      setCases(records); setRoster(nurses);
      setSelected(id => records.some(c => c.id === id) ? id : records[0]?.id || "");
    }).catch(exc => { if (!controller.signal.aborted) setError(errorMessage(exc)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [api, revision, user.role]);
  useEffect(() => {
    const controller = new AbortController();
    setAudit([]); setAdvice(undefined);
    if (selected && isStaff(user.role)) {
      void api.audit(selected, controller.signal).then(events => {
        if (!controller.signal.aborted) setAudit(events);
      }).catch(exc => { if (!controller.signal.aborted) setError(errorMessage(exc)); });
    }
    return () => controller.abort();
  }, [api, selected, revision, user.role]);
  async function operation(fn: () => Promise<void>) {
    if (pending || loading) return;
    setPending(true); setError(""); setMessage("");
    try { await fn(); } catch (exc) { setError(errorMessage(exc)); }
    finally { setPending(false); }
  }
  function run(action: Action, value: string | null = null) {
    if (!current) return Promise.resolve();
    return operation(async () => {
      try {
        const result = await api.command(current.id, { action, value, expected_version: current.version, idempotency_key: crypto.randomUUID() });
        setMessage(humanize(result.outcome));
      } finally { reload(); }
    });
  }
  function requestAdvice() {
    if (!current) return Promise.resolve();
    return operation(async () => {
      const result = await api.advice(current.id, current.version);
      setAdvice(result);
      setAudit(await api.audit(current.id));
    });
  }
  function reset() {
    return operation(async () => { await api.reset(); setMessage("Synthetic workspace restored."); reload(); });
  }
  return { cases, roster, current, selected, setSelected, audit, advice, loading, pending, error, message, reload, run, requestAdvice, reset };
}
