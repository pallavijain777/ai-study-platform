import { ArrowRight, ArrowUp, Bot, ExternalLink } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { AGENTS, AgentMap, StepList, withStep } from "../components/AgentFlow";
import { DeleteButton, ErrorNote, Loading, Prose, Spinner, useLoad } from "../components/ui";
import { api, stream } from "../lib/api";
import { useSession } from "../lib/session";

const OPEN = {
  quiz: (id) => [`quizzes/${id}`, "Start the quiz"],
  mindmap: (id) => [`mindmaps?open=${id}`, "Open the mind map"],
  notes: (id) => [`notes?open=${id}`, "Read the notes"],
};

const SAMPLE_IDEAS = {
  "Security Onboarding": ["I clicked a link in a strange email. What now?", "Quiz me on phishing", "What does the policy say about AI tools?", "Draw a mind map of reporting incidents"],
  "Cell Biology": ["Explain respiration with a simple example", "Quiz me on cell division", "Draw a mind map of genetics", "What does my material say about ATP?"],
};

function Source({ s }) {
  return (
    <details className="max-w-full rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs open:w-full">
      <summary className="cursor-pointer text-body"><b className="text-brand-ink">[{s.n}]</b> {s.filename}</summary>
      <p className="mt-2 whitespace-pre-wrap text-muted">{s.text}</p>
      {/^https?:/.test(s.url || "") && (
        <a href={s.url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-brand-ink hover:underline">Open page <ExternalLink size={12} /></a>
      )}
    </details>
  );
}

function Reply({ m, wid, onTrace }) {
  const worker = m.trace?.filter((s) => s.agent !== "router").at(-1)?.agent;
  const [path, label] = m.artifact ? OPEN[m.artifact.kind](m.artifact.id) : [];
  return (
    <div className="flex gap-3">
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-navy text-white"><Bot size={16} /></span>
      <div className="min-w-0 flex-1 pt-1">
        {m.content ? <Prose>{m.content}</Prose> : <span className="flex items-center gap-2 text-sm text-muted"><Spinner /> Working on it…</span>}
        {path && <Link to={`/w/${wid}/${path}`} className="btn btn-ghost mt-3">{label} <ArrowRight size={15} /></Link>}
        {m.sources?.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{m.sources.map((s) => <Source key={s.n} s={s} />)}</div>}
        {m.id && worker && (
          <button onClick={() => onTrace(m.trace)} className="mt-2 block text-xs text-muted hover:text-ink hover:underline">Answered by the {AGENTS[worker]?.name} agent · see steps</button>
        )}
      </div>
    </div>
  );
}

export default function Tutor() {
  const { wid } = useParams();
  const { ai, web } = useSession();
  const location = useLocation();
  const navigate = useNavigate();
  const { data: messages, setData: setMessages, error: loadError } = useLoad(`/workspaces/${wid}/chat`);
  const { data: ws } = useLoad(`/workspaces/${wid}`);
  const [text, setText] = useState(location.state?.ask || "");
  const [live, setLive] = useState(null); // the reply being written
  const [steps, setSteps] = useState([]);
  const [error, setError] = useState("");
  const end = useRef(null);

  useEffect(() => {
    if (location.state?.ask) navigate(location.pathname, { replace: true }); // don't refill the box on refresh
  }, []);
  useEffect(() => {
    if (messages?.length || live) end.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [messages, live]);

  const ask = async (question) => {
    if (!question.trim() || live) return;
    setText("");
    setError("");
    setSteps([]);
    setLive({ question, content: "" });
    try {
      const done = await stream(`/workspaces/${wid}/chat`, { message: question }, (e) => {
        if (e.type === "step") setSteps((s) => withStep(s, e));
        if (e.type === "token") setLive((l) => ({ ...l, content: l.content + e.text }));
      });
      setMessages((m) => [...m, { id: `q${done.message.id}`, role: "user", content: question }, done.message]);
    } catch (err) {
      setError(err);
      setText(question);
    }
    setLive(null);
  };

  if (loadError) return <ErrorNote>{loadError}</ErrorNote>;
  if (!messages || !ws) return <Loading />;
  const ideas = (ws.is_sample && SAMPLE_IDEAS[ws.name])
    || [`Explain the basics of ${ws.name}`, `Quiz me on ${ws.name}`, `Draw a mind map of ${ws.name}`, `Write notes on ${ws.name}`];
  const shown = live ? [...messages, { id: "live", role: "user", content: live.question }] : messages;

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
      <section className="flex min-h-[calc(100vh-8rem)] flex-col">
        <div className="flex-1 space-y-7 pb-6">
          {shown.length === 0 && (
            <div className="pt-6">
              <h1 className="text-xl font-semibold tracking-tight text-ink">What would you like to learn?</h1>
              <p className="mt-1 text-sm text-muted">Ask in your own words. The right agent picks it up.{ai && <> Or <Link className="font-semibold text-brand-ink hover:underline" to={`/w/${wid}/materials`}>build a whole course</Link> in one go{ws.documents === 0 && ", or upload a document so answers come with sources"}.</>}</p>
              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {ideas.map((q) => (
                  <button key={q} disabled={!ai} onClick={() => ask(q)} className="card px-4 py-3.5 text-left text-sm text-ink transition enabled:hover:border-brand/50 disabled:opacity-60">{q}</button>
                ))}
              </div>
            </div>
          )}
          {shown.map((m) =>
            m.role === "user"
              ? <div key={m.id} className="ml-auto w-fit max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-md bg-navy px-4 py-2.5 text-[15px] text-white">{m.content}</div>
              : <Reply key={m.id} m={m} wid={wid} onTrace={setSteps} />
          )}
          {live && <Reply m={{ content: live.content }} wid={wid} />}
          <div ref={end} className="scroll-mb-32" />
        </div>
        <div className="sticky bottom-0 space-y-2 bg-paper pb-4 pt-2">
          <ErrorNote>{error}</ErrorNote>
          {!ai && <p className="rounded-lg border border-line bg-surface px-3 py-2 text-sm">Live AI isn't switched on yet. Quizzes, flashcards, notes and progress in the sample courses all work.</p>}
          <form onSubmit={(e) => { e.preventDefault(); ask(text); }} className="card flex items-end gap-2 p-2 focus-within:border-brand">
            <textarea
              rows={1} value={text} disabled={!ai} maxLength={4000} aria-label="Your question" placeholder="Ask a question, or say “quiz me”"
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  ask(text);
                }
              }}
              className="field-sizing-content max-h-40 min-h-9 flex-1 resize-none bg-transparent px-2 py-1.5 text-[15px] text-ink outline-none placeholder:text-muted"
            />
            <button aria-label="Send" disabled={!ai || !!live || !text.trim()} className="btn btn-primary h-9 w-9 shrink-0 !p-0">{live ? <Spinner /> : <ArrowUp size={17} />}</button>
          </form>
        </div>
      </section>
      <aside className="order-first lg:order-none">
        <div className="card p-4 lg:sticky lg:top-20">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Live agent view</h2>
            {messages.length > 0 && (
              <DeleteButton what="this conversation" onDelete={async () => {
                await api.del(`/workspaces/${wid}/chat`);
                setMessages([]);
                setSteps([]);
              }} />
            )}
          </div>
          <div className="hidden lg:block"><AgentMap steps={steps} web={web} compact /></div>
          <div className="lg:mt-4 lg:border-t lg:border-line lg:pt-4">
            {steps.length ? <StepList steps={steps} /> : <p className="text-xs text-muted">Ask something to see which agent answers and how long each step takes.</p>}
          </div>
        </div>
      </aside>
    </div>
  );
}
