import { ArrowLeft, ArrowRight, Check, Download, MessagesSquare, Printer, RotateCcw, X } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { ErrorNote, GeneralNote, Loading, Spinner, useLoad } from "../components/ui";
import { api, saveBlob } from "../lib/api";
import { useSession } from "../lib/session";
import { PractiseButton } from "./Quizzes";

function Take({ quiz, onDone }) {
  const general = useLocation().state?.general;
  const [at, setAt] = useState(0);
  const [answers, setAnswers] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const q = quiz.questions[at];
  const last = at === quiz.questions.length - 1;
  const set = (v) => setAnswers({ ...answers, [q.id]: v });
  const blank = quiz.questions.filter((x) => !answers[x.id]?.trim()).length;
  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      onDone(await api.post(`/quizzes/${quiz.id}/submit`, { answers }));
      window.scrollTo(0, 0);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };
  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-xl font-semibold tracking-tight text-ink">{quiz.title}</h1>
      {quiz.focus.length > 1 && <p className="mt-1 text-sm text-muted">Chosen for you: {quiz.focus.join(", ")}</p>}
      {general && <GeneralNote className="mt-1" />}
      <div className="mt-5 flex gap-1.5">
        {quiz.questions.map((x, i) => (
          <button key={x.id} aria-label={`Question ${i + 1}${answers[x.id] ? ", answered" : ""}`} aria-current={i === at} onClick={() => setAt(i)}
            className={`h-1.5 flex-1 rounded-full ${i === at ? "bg-brand" : answers[x.id] ? "bg-brand/45" : "bg-line"}`} />
        ))}
      </div>
      <div className="card mt-5 p-6 sm:p-8">
        <div className="flex justify-between gap-3 text-xs text-muted"><span>Question {at + 1} of {quiz.questions.length}</span><span>{q.topic} · {q.difficulty}</span></div>
        <h2 id="question" className="mt-3 text-lg font-semibold leading-snug text-ink">{q.text}</h2>
        {q.options ? (
          <div role="radiogroup" aria-labelledby="question" className="mt-5 space-y-2.5">
            {q.options.map((o, i) => {
              const on = answers[q.id] === o;
              return (
                <button key={o} role="radio" aria-checked={on} onClick={() => set(o)} className={`flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-[15px] transition ${on ? "border-brand bg-brand/8 text-ink" : "border-line hover:bg-soft"}`}>
                  <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-md text-xs font-semibold ${on ? "bg-[#2563eb] text-white" : "bg-soft text-muted"}`}>{"ABCDEF"[i]}</span>{o}
                </button>
              );
            })}
          </div>
        ) : (
          <textarea key={q.id} autoFocus rows={3} maxLength={2000} aria-labelledby="question" className="field mt-5" placeholder="Answer in your own words" value={answers[q.id] || ""} onChange={(e) => set(e.target.value)} />
        )}
      </div>
      <div className="mt-4"><ErrorNote>{error}</ErrorNote></div>
      <div className="mt-4 flex items-center justify-between gap-3">
        <button className="btn btn-ghost" disabled={at === 0} onClick={() => setAt(at - 1)}><ArrowLeft size={16} /> Back</button>
        {last ? (
          <div className="flex items-center gap-3">
            {blank > 0 && <span className="text-xs text-muted">{blank} not answered</span>}
            <button className="btn btn-primary" disabled={busy || blank === quiz.questions.length} onClick={submit}>{busy && <Spinner />} {busy ? "Marking…" : "Finish quiz"}</button>
          </div>
        ) : <button className="btn btn-primary" onClick={() => setAt(at + 1)}>Next <ArrowRight size={16} /></button>}
      </div>
    </div>
  );
}

function saveCsv(quiz) {
  // A leading ' stops spreadsheets from running an answer as a formula.
  const cell = (v) => `"${String(v ?? "").replace(/^([=+\-@])/, "'$1").replaceAll('"', '""')}"`;
  const rows = quiz.questions.map((q) => [q.topic, q.text, q.given_answer, q.answer, q.is_correct ? "Yes" : "No"]);
  const text = [["Topic", "Question", "Your answer", "Correct answer", "Correct"], ...rows].map((r) => r.map(cell).join(",")).join("\r\n");
  saveBlob(new Blob(["﻿" + text], { type: "text/csv" }), `${quiz.title}.csv`);
}

function Answer({ q, i, wid }) {
  const { ai } = useSession();
  return (
    <li className="card break-inside-avoid p-5">
      <div className="flex items-start gap-3">
        <span className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full ${q.is_correct ? "bg-ok/15 text-ok" : "bg-bad/15 text-bad"}`}>
          {q.is_correct ? <Check size={14} strokeWidth={3} aria-label="Correct" /> : <X size={14} strokeWidth={3} aria-label="Wrong" />}
        </span>
        <div className="min-w-0 flex-1 text-sm">
          <div className="text-[15px] font-medium text-ink">{i + 1}. {q.text}</div>
          {!q.is_correct && <p className="mt-2 text-muted">You answered: {q.given_answer || "nothing"}</p>}
          <p className="mt-1">Correct answer: <b className="font-semibold text-ink">{q.answer}</b></p>
          <p className="mt-2 leading-relaxed">{q.explanation}</p>
          {!q.is_correct && ai && (
            <Link to={`/w/${wid}`} state={{ ask: `I got this wrong: "${q.text}" Please explain it simply.` }} className="no-print mt-3 inline-flex items-center gap-1.5 font-medium text-brand-ink hover:underline">
              <MessagesSquare size={14} /> Ask the tutor
            </Link>
          )}
        </div>
      </div>
    </li>
  );
}

function Results({ quiz, wid }) {
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const right = quiz.questions.filter((q) => q.is_correct).length;
  const missed = [...new Set(quiz.questions.filter((q) => !q.is_correct).map((q) => q.topic))];
  const retake = () => api.post(`/quizzes/${quiz.id}/retake`).then((q) => navigate(`/w/${wid}/quizzes/${q.id}`)).catch((e) => setError(e));
  return (
    <div className="mx-auto max-w-3xl">
      <div className="card p-6 sm:p-8">
        <div className="text-sm text-muted">{quiz.title}</div>
        <div className="mt-1 flex items-baseline gap-3">
          <span className="text-4xl font-semibold tracking-tight text-ink">{quiz.score}%</span>
          <span className="text-sm">{right} of {quiz.questions.length} correct</span>
        </div>
        <p className="mt-3 text-sm">{missed.length ? <>Work on next: <b className="font-semibold text-ink">{missed.join(", ")}</b></> : "All correct. Well done."}</p>
        <div className="no-print mt-5 flex flex-wrap gap-2">
          <PractiseButton wid={wid}>Practise weak topics</PractiseButton>
          <Link className="btn btn-ghost" to={`/w/${wid}/progress`}>See progress</Link>
          <button className="btn btn-ghost" onClick={retake}><RotateCcw size={15} /> Retake</button>
          <button className="btn btn-ghost" onClick={() => saveCsv(quiz)}><Download size={15} /> CSV</button>
          <button className="btn btn-ghost" onClick={() => window.print()}><Printer size={15} /> Print or PDF</button>
        </div>
        <ErrorNote>{error}</ErrorNote>
      </div>
      <ol className="mt-5 space-y-3">{quiz.questions.map((q, i) => <Answer key={q.id} q={q} i={i} wid={wid} />)}</ol>
    </div>
  );
}

export default function Quiz() {
  const { wid, qid } = useParams();
  const { data, setData, error } = useLoad(`/quizzes/${qid}`);
  if (error) return <ErrorNote>{error}</ErrorNote>;
  if (!data) return <Loading />;
  return data.submitted_at ? <Results quiz={data} wid={wid} /> : <Take key={data.id} quiz={data} onDone={setData} />;
}
