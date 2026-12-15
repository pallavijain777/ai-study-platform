import { AlertCircle, ArrowUpRight, GraduationCap, Info, Loader2, MessagesSquare, Moon, Sparkles, Sun, Trash2, Upload, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { Link, useNavigate } from "react-router-dom";
import remarkGfm from "remark-gfm";
import { api } from "../lib/api";
import { useDemo, useSession } from "../lib/session";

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

export function HireLink({ children = "Hire me on Upwork", className = "font-semibold text-brand-ink hover:underline" }) {
  return <a href="https://www.upwork.com/freelancers/~014829cdf53bdcf5f4" target="_blank" rel="noopener" className={`inline-flex items-center gap-1 ${className}`}>{children} <ArrowUpRight size={14} /></a>;
}

/** Shows an error message, or an Error. Reaching a usage limit isn't a fault, so it looks calmer and offers a next step. */
export function ErrorNote({ children }) {
  if (!children) return null;
  if (["budget", "user_limit", "busy"].includes(children.code))
    return (
      <div role="alert" className="rounded-lg border border-line bg-surface px-3 py-2.5 text-sm text-ink">
        <p>{children.message}</p>
        {children.code !== "busy" && <p className="mt-1 text-body">Want something like this without the demo limits? <HireLink>Discuss your project on Upwork</HireLink></p>}
      </div>
    );
  return (
    <p role="alert" className="flex items-start gap-2 rounded-lg border border-bad/25 bg-bad/8 px-3 py-2 text-sm text-bad">
      <AlertCircle size={16} className="mt-0.5 shrink-0" /> <span>{children.message ?? children}</span>
    </p>
  );
}

/** Shown when the learner asked for something their uploads don't cover. */
export function GeneralNote({ className = "" }) {
  return <p className={`flex items-center gap-2 text-sm text-muted ${className}`}><Info size={15} className="shrink-0" /> Your material doesn't cover this topic, so it uses general knowledge.</p>;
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

/** An empty page shows every way to start, so nobody needs a file to try the app. */
export function StartHere({ icon: Icon, title, wid }) {
  const { ai } = useSession();
  const demo = useDemo(useNavigate(), "training");
  const option = "btn btn-ghost !px-3 !py-1.5 text-[13px]";
  return (
    <div className="card grid place-items-center px-6 py-12 text-center">
      <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand/10 text-brand-ink"><Icon size={20} /></span>
      <h2 className="mt-4 font-semibold text-ink">{title}</h2>
      <p className="mt-1 max-w-md text-sm text-muted">
        {ai
          ? "Type a topic in the box above and the agents start from general knowledge. Upload a document and everything here follows it instead, with sources."
          : "Live AI is off on this copy, but the sample course has notes, flashcards, quizzes and progress to explore."}
      </p>
      <div className="mt-5 flex flex-wrap justify-center gap-2">
        {ai && <Link className={option} to={`/w/${wid}`}><MessagesSquare size={14} /> Ask the tutor</Link>}
        {ai && <Link className={option} to={`/w/${wid}/materials`}><Upload size={14} /> Upload a document</Link>}
        <button className={option} onClick={demo.start} disabled={demo.busy}>{demo.busy ? <Spinner size={14} /> : <GraduationCap size={14} />} Open the sample course</button>
      </div>
      {demo.error && <div className="mt-3"><ErrorNote>{demo.error}</ErrorNote></div>}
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
      setError(e);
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
  const [general, setGeneral] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setBusy(true);
    setError("");
    setGeneral(false);
    try {
      const made = await api.post(path, { topic });
      setGeneral(made.from_material === false);
      onCreated(made);
      setTopic("");
    } catch (err) {
      setError(err);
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
      {general && <GeneralNote />}
    </div>
  );
}

/** Loads data for a page. */
export function useLoad(path) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const reload = useCallback(() => api.get(path).then(setData).catch((e) => setError(e)), [path]);
  useEffect(() => {
    setData(null);
    setError("");
    reload();
  }, [reload]);
  return { data, setData, error, reload };
}

export const day = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" });
