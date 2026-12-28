import { useEffect, useId, useRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { statusKind, statusLabel } from "../workspaceUtils";

export function Button({ variant = "primary", className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "light" | "ghost" | "danger";
}) {
  return <button type="button" {...props} className={`btn ${variant} ${className}`}/>;
}

export function Status({ value }: { value: string }) {
  return <span className={`status ${statusKind(value)}`}><i/>{statusLabel(value)}</span>;
}

export function Alert({ children, kind = "info" }: { children: ReactNode; kind?: "info" | "error" | "warning" | "success" }) {
  return <div className={`alert ${kind}`} role={kind === "error" ? "alert" : "status"}>{children}</div>;
}

export function Panel({ title, subtitle, extra, children, className = "" }: {
  title: string; subtitle?: string; extra?: ReactNode; children: ReactNode; className?: string;
}) {
  return <section className={`panel ${className}`}>
    <div className="panel-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{extra}</div>
    {children}
  </section>;
}

export function Dialog({ title, pending, onClose, children }: {
  title: string; pending: boolean; onClose: () => void; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return <dialog ref={ref} className="dialog" aria-labelledby={id} onCancel={event => { event.preventDefault(); if (!pending) onClose(); }}>
    <div className="panel-heading"><h2 id={id}>{title}</h2><Button variant="ghost" aria-label="Close" disabled={pending} onClick={onClose}>×</Button></div>
    <div className="dialog-body">{children}</div>
  </dialog>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}
