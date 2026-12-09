import { AlertCircle, Loader2, Moon, Sparkles, Sun, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { Link } from "react-router-dom";
import remarkGfm from "remark-gfm";
import { api } from "../lib/api";

export function Brand({ dark = false, to = "/" }) {
  return (
    <Link to={to} className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="h-8 w-8" />
      <span className={`text-[15px] font-semibold tracking-tight ${dark ? "text-white" : "text-ink"}`}>Agent Learn</span>
    </Link>
  );
}

export function ThemeToggle({ className = "" }) {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const toggle = () => {
    document.documentElement.classList.toggle("dark", !dark);
    localStorage.setItem("agent-learn-theme", dark ? "light" : "dark");
    setDark(!dark);
  };
  const label = dark ? "Switch to light theme" : "Switch to dark theme";
  return (
    <button onClick={toggle} aria-label={label} title={label} className={`grid h-9 w-9 place-items-center rounded-lg text-muted hover:bg-soft hover:text-ink ${className}`}>
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}

export const Spinner = ({ size = 16 }) => <Loader2 size={size} className="animate-spin" aria-hidden />;

export function Loading({ full }) {
  return <div className={`grid place-items-center text-muted ${full ? "min-h-screen" : "py-24"}`} role="status" aria-label="Loading"><Spinner size={22} /></div>;
}

export function ErrorNote({ children }) {
  if (!children) return null;
  return (
    <p role="alert" className="flex items-start gap-2 rounded-lg border border-bad/25 bg-bad/8 px-3 py-2 text-sm text-bad">
      <AlertCircle size={16} className="mt-0.5 shrink-0" /> <span>{children}</span>
    </p>
  );
}

export function PageHead({ title, sub, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-ink">{title}</h1>
        {sub && <p className="mt-1 max-w-2xl text-sm text-muted">{sub}</p>}
      </div>
      {children}
    </div>
  );
}

export function Empty({ icon: Icon, title, children }) {
  return (
    <div className="card grid place-items-center px-6 py-14 text-center">
      <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand/10 text-brand-ink"><Icon size={20} /></span>
      <h2 className="mt-4 font-semibold text-ink">{title}</h2>
      <p className="mt-1 max-w-sm text-sm text-muted">{children}</p>
    </div>
  );
}

export const Prose = ({ children, className = "" }) => (
  <div className={`prose text-[15px] leading-relaxed ${className}`}><Markdown remarkPlugins={[remarkGfm]}>{children}</Markdown></div>
);

export function Modal({ title, onClose, children, wide }) {
  const ref = useRef(null);
  useEffect(() => {
    ref.current.showModal();
    ref.current.querySelector("input, textarea")?.focus(); // otherwise the close button gets it
  }, []);
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current.close()}
      className={`m-auto w-[calc(100%-2rem)] rounded-xl border border-line bg-surface p-0 text-body shadow-2xl backdrop:bg-black/50 ${wide ? "max-w-3xl" : "max-w-md"}`}>
      <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-3.5">
        <h2 className="truncate font-semibold text-ink">{title}</h2>
        <button onClick={() => ref.current.close()} aria-label="Close" className="rounded-md p-1 text-muted hover:bg-soft hover:text-ink"><X size={18} /></button>
      </div>
      <div className="p-5">{children}</div>
    </dialog>
  );
}

/** Small delete button that asks for confirmation first. */
export function DeleteButton({ what, onDelete }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const go = async () => {
    setBusy(true);
    try {
      await onDelete();
      setOpen(false);
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  };
  return (
    <>
      <button type="button" aria-label={`Delete ${what}`} title="Delete" onClick={(e) => { e.preventDefault(); e.stopPropagation(); setOpen(true); }}
        className="relative z-10 rounded-md p-1.5 text-muted hover:bg-soft hover:text-bad"><Trash2 size={16} /></button>
      {open && (
        <div onClick={(e) => e.stopPropagation()}>
          <Modal title={`Delete ${what}?`} onClose={() => setOpen(false)}>
            <p className="text-sm">This can't be undone.</p>
            <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>
            <div className="mt-5 flex justify-end gap-2">
              <button className="btn btn-ghost" onClick={() => setOpen(false)}>Cancel</button>
              <button className="btn bg-red-700 text-white hover:bg-red-800" disabled={busy} onClick={go}>{busy && <Spinner />} Delete</button>
            </div>
          </Modal>
        </div>
      )}
    </>
  );
}

/** Type a topic, let the AI create something from it. */
export function TopicForm({ placeholder, button, path, onCreated }) {
  const [topic, setTopic] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const submit = async (e) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setBusy(true);
    setError("");
    try {
      onCreated(await api.post(path, { topic }));
      setTopic("");
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  };
  return (
    <div className="space-y-2">
      <form onSubmit={submit} className="flex gap-2">
        <input className="field" value={topic} maxLength={200} onChange={(e) => setTopic(e.target.value)} placeholder={placeholder} aria-label={placeholder} />
        <button className="btn btn-primary" disabled={busy || !topic.trim()}>{busy ? <Spinner /> : <Sparkles size={16} />} {busy ? "Working…" : button}</button>
      </form>
      <ErrorNote>{error}</ErrorNote>
    </div>
  );
}

/** Loads data for a page. */
export function useLoad(path) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const reload = useCallback(() => api.get(path).then(setData).catch((e) => setError(e.message)), [path]);
  useEffect(() => {
    setData(null);
    setError("");
    reload();
  }, [reload]);
  return { data, setData, error, reload };
}

export const day = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" });
