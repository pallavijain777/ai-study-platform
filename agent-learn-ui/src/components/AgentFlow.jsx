import { Check, FileText, Globe, GraduationCap, Layers, ListChecks, Network, NotebookPen, Waypoints, X } from "lucide-react";
import { Spinner } from "./ui";

export const AGENTS = {
  router: { name: "Router", icon: Waypoints, job: "Picks who should answer" },
  tutor: { name: "Tutor", icon: GraduationCap, job: "Explains and solves" },
  documents: { name: "Documents", icon: FileText, job: "Reads your material" },
  quiz: { name: "Quiz", icon: ListChecks, job: "Writes questions" },
  mindmap: { name: "Mind map", icon: Network, job: "Draws the big picture" },
  notes: { name: "Notes", icon: NotebookPen, job: "Writes study notes" },
  web: { name: "Web", icon: Globe, job: "Searches the internet" },
  flashcards: { name: "Flashcards", icon: Layers, job: "Makes cards to revise" },
};

const seconds = (ms) => (ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`);

function Node({ id, state, off, compact }) {
  const { name, icon: Icon, job } = AGENTS[id];
  const look = {
    running: "agent-live border-brand bg-brand/10 text-ink",
    done: "border-brand/60 bg-brand/5 text-ink",
    error: "border-bad/60 bg-bad/5 text-ink",
  }[state];
  return (
    <div title={off ? "Not switched on" : job} className={`flex items-center gap-2.5 rounded-lg border px-2.5 py-2 transition-colors ${look || "border-line bg-surface text-body"} ${off ? "opacity-45" : ""}`}>
      <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-md ${look ? "bg-[#2563eb] text-white" : "bg-soft text-muted"}`}><Icon size={15} /></span>
      <span className="min-w-0">
        <span className="block text-[13px] font-medium leading-tight">{name}</span>
        {!compact && <span className="block truncate text-[11px] text-muted">{off ? "Not switched on" : job}</span>}
        {compact && off && <span className="block text-[11px] text-muted">Off</span>}
      </span>
    </div>
  );
}

/** The team diagram: the router on top, specialists below, lit up as they work. */
export function AgentMap({ steps, web = true, compact }) {
  const state = {};
  for (const s of steps) state[s.agent] = s.status;
  return (
    <div>
      <div className="mx-auto max-w-[200px]"><Node id="router" state={state.router} /></div>
      <svg viewBox="0 0 200 26" preserveAspectRatio="none" className="h-6 w-full text-line" aria-hidden>
        <path d="M100 0V13M50 26V13H150V26" fill="none" stroke="currentColor" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
      </svg>
      <div className="grid grid-cols-2 gap-2">
        {["tutor", "documents", "quiz", "mindmap", "notes", "web"].map((id) => <Node key={id} id={id} state={state[id]} off={id === "web" && !web} compact={compact} />)}
      </div>
    </div>
  );
}

export function StepList({ steps }) {
  return (
    <ol className="space-y-2.5" aria-live="polite">
      {steps.map((s) => (
        <li key={s.id} className="flex items-start gap-2.5 text-[13px]">
          <span className={`mt-0.5 grid h-[18px] w-[18px] shrink-0 place-items-center rounded-full ${s.status === "done" ? "bg-ok/15 text-ok" : s.status === "error" ? "bg-bad/15 text-bad" : "text-brand"}`}>
            {s.status === "done" ? <Check size={11} strokeWidth={3} /> : s.status === "error" ? <X size={11} strokeWidth={3} /> : <Spinner size={14} />}
          </span>
          <span className="min-w-0 flex-1">
            <span className="text-ink">{s.label}</span>
            {s.detail && <span className="block text-xs text-muted">{s.agent === "router" ? `Chose the ${AGENTS[s.detail]?.name ?? s.detail} agent` : s.detail}</span>}
          </span>
          {s.ms != null && <span className="text-xs tabular-nums text-muted">{seconds(s.ms)}</span>}
        </li>
      ))}
    </ol>
  );
}

/** Adds a new step, or updates the one already shown. */
export const withStep = (steps, s) => (steps.some((x) => x.id === s.id) ? steps.map((x) => (x.id === s.id ? s : x)) : [...steps, s]);
