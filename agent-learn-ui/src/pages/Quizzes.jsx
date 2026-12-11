import { ListChecks, Target } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { day, DeleteButton, Empty, ErrorNote, Loading, PageHead, Spinner, TopicForm, useLoad } from "../components/ui";
import { api } from "../lib/api";
import { useSession } from "../lib/session";

/** Starts a quiz on the weakest topics, or on one chosen topic. */
export function PractiseButton({ wid, focus, className = "btn btn-primary", children }) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const go = async () => {
    setBusy(true);
    setError("");
    try {
      const quiz = await api.post(`/workspaces/${wid}/quizzes`, { adaptive: true, focus });
      navigate(`/w/${wid}/quizzes/${quiz.id}`);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };
  return (
    <div>
      <button className={className} disabled={busy} onClick={go}>{busy ? <Spinner /> : <Target size={16} />} {children}</button>
      {error && <div className="mt-2 max-w-xs"><ErrorNote>{error}</ErrorNote></div>}
    </div>
  );
}

export default function Quizzes() {
  const { wid } = useParams();
  const { ai } = useSession();
  const navigate = useNavigate();
  const { data, setData, error } = useLoad(`/workspaces/${wid}/quizzes`);
  return (
    <>
      <PageHead title="Quizzes" sub="Practice quizzes pick questions from the topics you get wrong most.">
        {data?.some((q) => q.submitted_at) && <PractiseButton wid={wid}>Practise weak topics</PractiseButton>}
      </PageHead>
      {ai && (
        <div className="mb-6 max-w-xl">
          <TopicForm placeholder="Quiz me on…" button="Make a quiz" path={`/workspaces/${wid}/quizzes`} onCreated={(q) => navigate(`/w/${wid}/quizzes/${q.id}`, { state: { general: q.from_material === false } })} />
        </div>
      )}
      <ErrorNote>{error}</ErrorNote>
      {!data && !error && <Loading />}
      {data?.length === 0 && <Empty icon={ListChecks} title="No quizzes yet">Upload a document in Materials to get started.</Empty>}
      {data?.length > 0 && (
        <div className="card divide-y divide-line">
          {data.map((q) => (
            <div key={q.id} className="relative flex items-center gap-4 px-4 py-3.5 hover:bg-soft/60">
              <div className="min-w-0 flex-1">
                <Link to={`/w/${wid}/quizzes/${q.id}`} className="text-sm font-medium text-ink after:absolute after:inset-0">{q.title}</Link>
                <div className="truncate text-xs text-muted">
                  {q.count} questions · {q.submitted_at ? `Taken ${day(q.submitted_at)}` : "Not taken yet"}{q.focus.length > 1 && ` · ${q.focus.join(", ")}`}
                </div>
              </div>
              {q.submitted_at
                ? <span className="text-sm font-semibold tabular-nums text-ink">{q.score}%</span>
                : <span className="rounded-full bg-brand/10 px-2.5 py-1 text-xs font-medium text-brand-ink">Start</span>}
              <DeleteButton what={`“${q.title}”`} onDelete={async () => {
                await api.del(`/quizzes/${q.id}`);
                setData(data.filter((x) => x.id !== q.id));
              }} />
            </div>
          ))}
        </div>
      )}
    </>
  );
}
