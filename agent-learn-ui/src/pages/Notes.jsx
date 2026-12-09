import { Download, NotebookPen } from "lucide-react";
import { useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { day, DeleteButton, Empty, ErrorNote, Loading, PageHead, Prose, TopicForm, useLoad } from "../components/ui";
import { api, download } from "../lib/api";
import { useSession } from "../lib/session";

export default function Notes() {
  const { wid } = useParams();
  const { ai } = useSession();
  const [params, setParams] = useSearchParams();
  const { data, setData, error } = useLoad(`/workspaces/${wid}/notes`);
  const [problem, setProblem] = useState("");
  const open = data?.find((n) => String(n.id) === params.get("open")) || data?.[0];
  return (
    <>
      <PageHead title="Notes" sub="Clear study notes you can read here or download as a PDF." />
      {ai && data && (
        <div className="mb-6 max-w-xl">
          <TopicForm placeholder="Write notes on…" button="Write notes" path={`/workspaces/${wid}/notes`} onCreated={(n) => { setData([n, ...data]); setParams({ open: n.id }); }} />
        </div>
      )}
      <ErrorNote>{error || problem}</ErrorNote>
      {!data && !error && <Loading />}
      {data?.length === 0 && <Empty icon={NotebookPen} title="No notes yet">Upload a document in Materials to get started.</Empty>}
      {open && (
        <div className="grid gap-6 md:grid-cols-[220px_minmax(0,1fr)]">
          <ul className="space-y-1">
            {data.map((n) => (
              <li key={n.id}>
                <button onClick={() => setParams({ open: n.id })} className={`w-full rounded-lg px-3 py-2 text-left text-sm ${n.id === open.id ? "bg-brand/10 font-medium text-brand-ink" : "text-body hover:bg-soft"}`}>
                  {n.title}<span className="block text-xs font-normal text-muted">{day(n.created_at)}</span>
                </button>
              </li>
            ))}
          </ul>
          <article className="card p-6 sm:p-8">
            <div className="mb-5 flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4">
              <h2 className="text-lg font-semibold text-ink">{open.title}</h2>
              <div className="flex items-center gap-1">
                <button className="btn btn-ghost !px-3 !py-1.5 text-[13px]" onClick={() => download(`/notes/${open.id}/pdf`, `${open.title}.pdf`).catch((e) => setProblem(e.message))}><Download size={14} /> PDF</button>
                <DeleteButton what={`“${open.title}”`} onDelete={async () => {
                  await api.del(`/notes/${open.id}`);
                  setData(data.filter((x) => x.id !== open.id));
                  setParams({});
                }} />
              </div>
            </div>
            <Prose>{open.content}</Prose>
          </article>
        </div>
      )}
    </>
  );
}
