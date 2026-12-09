import { BarChart3, MessagesSquare, Trophy } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { day, Empty, ErrorNote, Loading, PageHead, useLoad } from "../components/ui";
import { useSession } from "../lib/session";
import { PractiseButton } from "./Quizzes";

const SMALL = "btn btn-ghost !px-3 !py-1.5 text-[13px]";

function ScoreTip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const s = payload[0].payload;
  return (
    <div className="rounded-lg border border-line bg-surface px-3 py-2 text-xs shadow-lg">
      <div className="text-sm font-semibold text-ink">{s.score}%</div>
      <div className="text-body">{s.title}</div>
      <div className="text-muted">{day(s.date)}</div>
    </div>
  );
}

function Stat({ label, value, note }) {
  return (
    <div className="card p-5">
      <div className="text-[13px] text-muted">{label}</div>
      <div className="mt-1 text-2xl font-semibold tracking-tight text-ink">{value}</div>
      <div className="mt-0.5 text-xs text-muted">{note}</div>
    </div>
  );
}

function Scores({ scores }) {
  const points = scores.slice(-12).map((s, i) => ({ ...s, i }));
  const tick = { fill: "var(--color-muted)", fontSize: 12 };
  return (
    <section className="card flex flex-col p-5">
      <h2 className="font-semibold text-ink">Quiz scores</h2>
      <p className="text-xs text-muted">{scores.length > 12 ? "Last 12 quizzes" : "Every quiz so far"}, oldest to newest</p>
      <div className="mt-4 min-h-56 flex-1" role="img" aria-label={`Quiz scores: ${points.map((p) => `${p.score}%`).join(", ")}`}>
        <ResponsiveContainer width="100%" height="100%" minHeight={224}>
          <LineChart data={points} margin={{ top: 8, right: 16, bottom: 0, left: -12 }}>
            <CartesianGrid vertical={false} stroke="var(--color-line)" />
            <XAxis dataKey="i" tickFormatter={(i) => (points[i] ? day(points[i].date) : "")} tick={tick} tickLine={false} axisLine={{ stroke: "var(--color-line)" }} minTickGap={24} padding={{ left: 12, right: 12 }} />
            <YAxis domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickFormatter={(v) => `${v}%`} tick={tick} tickLine={false} axisLine={false} />
            <Tooltip content={<ScoreTip />} cursor={{ stroke: "var(--color-muted)", strokeWidth: 1 }} />
            <Line
              dataKey="score" stroke="var(--color-brand)" strokeWidth={2} isAnimationActive={false}
              dot={{ r: 5, fill: "var(--color-brand)", stroke: "var(--color-surface)", strokeWidth: 2 }}
              activeDot={{ r: 6, stroke: "var(--color-surface)", strokeWidth: 2 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

export default function Progress() {
  const { wid } = useParams();
  const { ai } = useSession();
  const { data, error } = useLoad(`/workspaces/${wid}/progress`);
  if (error) return <ErrorNote>{error}</ErrorNote>;
  if (!data) return <Loading />;
  if (!data.scores.length)
    return (
      <>
        <PageHead title="Progress" />
        <Empty icon={BarChart3} title="Nothing to show yet">
          Finish one quiz and your strong and weak topics appear here. <Link to={`/w/${wid}/quizzes`} className="font-semibold text-brand-ink hover:underline">Go to quizzes</Link>
        </Empty>
      </>
    );

  const { topics, scores, next } = data;
  const average = Math.round(topics.reduce((sum, t) => sum + t.percent, 0) / topics.length);
  const latest = scores.at(-1).score;
  const change = latest - scores[0].score;
  const compare = scores.length === 1 ? "your first quiz" : change === 0 ? "same as your first quiz" : `${Math.abs(change)} points ${change > 0 ? "above" : "below"} your first quiz`;
  return (
    <>
      <PageHead title="Progress" sub={data.is_sample ? "The first three quiz results are sample data. Take a quiz and everything here updates." : "Updated after every quiz."}>
        <PractiseButton wid={wid}>Practise weak topics</PractiseButton>
      </PageHead>
      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Average mastery" value={`${average}%`} note={`across ${topics.length} ${topics.length === 1 ? "topic" : "topics"}`} />
        <Stat label="Latest quiz" value={`${latest}%`} note={compare} />
        <Stat label="Questions answered" value={data.answered} note={`in ${scores.length} ${scores.length === 1 ? "quiz" : "quizzes"}`} />
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <section className="card p-5">
          <h2 className="font-semibold text-ink">Mastery by topic</h2>
          <p className="text-xs text-muted">Share correct in the last 6 answers, weakest first</p>
          <ul className="mt-5 space-y-4">
            {topics.map((t) => (
              <li key={t.topic} title={`${t.topic}: ${t.percent}% (${t.answers} answers in total)`}>
                <div className="flex justify-between gap-3 text-sm"><span className="text-ink">{t.topic}</span><span className="tabular-nums text-body">{t.percent}%</span></div>
                <div className="mt-1.5 h-2 overflow-hidden rounded-r bg-soft"><div className="h-full rounded-r bg-brand" style={{ width: `${t.percent}%` }} /></div>
              </li>
            ))}
          </ul>
        </section>
        <Scores scores={scores} />
      </div>
      <section className="card mt-4 p-5">
        <h2 className="font-semibold text-ink">What to study next</h2>
        {next.length === 0 ? (
          <p className="mt-2 flex items-center gap-2 text-sm"><Trophy size={16} className="text-brand" /> Every topic is at 70% or higher. Keep practising to get harder questions.</p>
        ) : (
          <ul className="mt-2 divide-y divide-line">
            {next.map((t) => (
              <li key={t.topic} className="flex flex-wrap items-center gap-3 py-3">
                <span className="min-w-40 flex-1 text-sm"><span className="font-medium text-ink">{t.topic}</span><span className="block text-xs text-muted">{t.percent}% correct recently</span></span>
                {ai && <Link to={`/w/${wid}`} state={{ ask: `Explain ${t.topic.toLowerCase()} simply. I keep getting it wrong.` }} className={SMALL}><MessagesSquare size={14} /> Ask the tutor</Link>}
                <PractiseButton wid={wid} focus={t.topic} className={SMALL}>Practise</PractiseButton>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
