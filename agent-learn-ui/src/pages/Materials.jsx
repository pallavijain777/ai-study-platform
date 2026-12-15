import { Download, Eye, FileText, Sparkles, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { StepList, withStep } from "../components/AgentFlow";
import { day, DeleteButton, ErrorNote, Loading, Modal, PageHead, Spinner, useLoad } from "../components/ui";
import { api, download, stream } from "../lib/api";
import { useSession } from "../lib/session";

const ICON = "rounded-md p-1.5 text-muted hover:bg-soft hover:text-ink";

function Preview({ id, onClose }) {
  const { data, error } = useLoad(`/documents/${id}`);
  return (
    <Modal wide title={data?.filename || "Preview"} onClose={onClose}>
      <ErrorNote>{error}</ErrorNote>
      {!data && !error && <Loading />}
      {data && <div className="max-h-[65vh] overflow-y-auto whitespace-pre-wrap text-sm leading-relaxed">{data.text}</div>}
    </Modal>
  );
}

function Job({ job, wid, onClear }) {
  return (
    <div className="card p-6">
      <h2 className="font-semibold text-ink">{job.done ? `Your course is ready: ${job.done.title}` : `Building a course from ${job.name}`}</h2>
      <div className="mt-4 max-w-md">
        {job.steps.length ? <StepList steps={job.steps} /> : <p className="flex items-center gap-2 text-sm text-muted"><Spinner /> {job.uploading ? "Reading your document…" : "Starting…"}</p>}
      </div>
      {job.done && (
        <div className="mt-5 flex flex-wrap gap-2">
          {job.done.quiz_id && <Link className="btn btn-primary" to={`/w/${wid}/quizzes/${job.done.quiz_id}`}>Take the quiz</Link>}
          <Link className="btn btn-ghost" to={`/w/${wid}/notes`}>Notes</Link>
          <Link className="btn btn-ghost" to={`/w/${wid}/flashcards`}>Flashcards</Link>
          <Link className="btn btn-ghost" to={`/w/${wid}/mindmaps`}>Mind map</Link>
          <button className="btn text-muted hover:text-ink" onClick={onClear}>Add another</button>
        </div>
      )}
    </div>
  );
}

export default function Materials() {
  const { wid } = useParams();
  const { ai } = useSession();
  const { data: docs, setData: setDocs, error: loadError } = useLoad(`/workspaces/${wid}/documents`);
  const input = useRef(null);
  const [over, setOver] = useState(false);
  const [job, setJob] = useState(null); // { name, steps, done }
  const [error, setError] = useState("");
  const [preview, setPreview] = useState(null);
  const busy = job && !job.done;

  const build = async (doc) => {
    setError("");
    setJob({ name: doc.filename, steps: [] });
    try {
      const done = await stream(`/documents/${doc.id}/course`, {}, (e) => e.type === "step" && setJob((j) => ({ ...j, steps: withStep(j.steps, e) })));
      setJob((j) => ({ ...j, done }));
    } catch (e) {
      setJob(null);
      setError(e);
    }
  };
  const upload = async (file) => {
    if (!file || busy) return;
    setError("");
    if (file.size > 10 * 1024 * 1024) return setError("That file is too large. The limit is 10 MB.");
    setJob({ name: file.name, steps: [], uploading: true });
    const form = new FormData();
    form.append("file", file);
    try {
      const doc = await api.post(`/workspaces/${wid}/documents`, form);
      setDocs((d) => [doc, ...(d || [])]);
      if (ai) await build(doc);
      else setJob(null);
    } catch (e) {
      setJob(null);
      setError(e);
    }
  };

  return (
    <>
      <PageHead title="Materials" sub="Upload one document and the agents turn it into notes, flashcards, a mind map and a first quiz." />
      <div className="space-y-4">
        {job ? <Job job={job} wid={wid} onClear={() => setJob(null)} /> : (
          <button
            type="button" onClick={() => input.current.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); upload(e.dataTransfer.files[0]); }}
            className={`grid w-full place-items-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition ${over ? "border-brand bg-brand/5" : "border-line bg-surface hover:border-brand/50"}`}
          >
            <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand/10 text-brand-ink"><UploadCloud size={21} /></span>
            <span className="mt-4 font-semibold text-ink">Drop a file here, or click to choose</span>
            <span className="mt-1 text-sm text-muted">PDF, Word, text or a photo of a page. Up to 10 MB.</span>
            {!ai && <span className="mt-2 text-sm text-warn">AI is off, so files are saved but no course is made yet.</span>}
          </button>
        )}
        <input ref={input} type="file" hidden accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg" onChange={(e) => { upload(e.target.files[0]); e.target.value = ""; }} />
        <ErrorNote>{error || loadError}</ErrorNote>
        {ai && docs?.length === 0 && !job && (
          <p className="text-sm text-muted">No document to hand? <Link className="font-semibold text-brand-ink hover:underline" to={`/w/${wid}`}>Ask the tutor</Link> or <Link className="font-semibold text-brand-ink hover:underline" to={`/w/${wid}/quizzes`}>make a quiz from a topic</Link> instead. You can add a file later.</p>
        )}
      </div>
      {!docs && !loadError && <Loading />}
      {docs?.length > 0 && (
        <div className="card mt-6 divide-y divide-line">
          {docs.map((d) => (
            <div key={d.id} className="flex items-center gap-2 px-4 py-3">
              <FileText size={18} className="mr-1 shrink-0 text-muted" />
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium text-ink">{d.filename}</div>
                <div className="text-xs text-muted">Added {day(d.uploaded_at)}{!d.complete && " · Very long file: only the first 250,000 characters are used"}</div>
              </div>
              <button className="btn btn-ghost !px-3 !py-1.5 text-[13px]" aria-label={`Make a course from ${d.filename}`} disabled={!ai || busy} onClick={() => build(d)}><Sparkles size={14} /><span className="hidden sm:inline">Make a course</span></button>
              <button aria-label={`Preview ${d.filename}`} title="Preview" onClick={() => setPreview(d.id)} className={ICON}><Eye size={16} /></button>
              <button aria-label={`Download ${d.filename}`} title="Download" onClick={() => download(`/documents/${d.id}/file`, d.filename).catch((e) => setError(e))} className={ICON}><Download size={16} /></button>
              <DeleteButton what={d.filename} onDelete={async () => {
                await api.del(`/documents/${d.id}`);
                setDocs(docs.filter((x) => x.id !== d.id));
              }} />
            </div>
          ))}
        </div>
      )}
      {preview && <Preview id={preview} onClose={() => setPreview(null)} />}
    </>
  );
}
