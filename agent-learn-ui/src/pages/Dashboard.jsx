import { ArrowRight, FolderPlus, Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { DeleteButton, Empty, ErrorNote, Loading, Modal, PageHead, Spinner, useLoad } from "../components/ui";
import { api } from "../lib/api";
import { useSession } from "../lib/session";

function NewWorkspace({ onClose }) {
  const navigate = useNavigate();
  const { ai } = useSession();
  const [build, setBuild] = useState(true);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const ws = await api.post("/workspaces/", { name });
      if (ai && build) navigate(`/w/${ws.id}/materials`, { state: { build: ws.name } });
      else navigate(`/w/${ws.id}`); // the tutor works from the name alone; uploading is optional
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };
  return (
    <Modal title="New workspace" onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-ink">What do you want to learn?</span>
          <input autoFocus className="field" maxLength={80} value={name} onChange={(e) => setName(e.target.value)} placeholder="For example: Photosynthesis" />
          <span className="mt-1.5 block text-xs text-muted">No file needed to start. You can upload your own notes or a textbook chapter later.</span>
        </label>
        {ai && (
          <label className="flex items-start gap-2.5 text-sm text-body">
            <input type="checkbox" className="mt-0.5 accent-brand" checked={build} onChange={(e) => setBuild(e.target.checked)} />
            <span>Build a course on it now: notes, flashcards, a mind map and a first quiz, in about 20 seconds</span>
          </label>
        )}
        <ErrorNote>{error}</ErrorNote>
        <button className="btn btn-primary w-full" disabled={busy || !name.trim()}>{busy && <Spinner />} {ai && build ? "Create and build the course" : "Create workspace"}</button>
      </form>
    </Modal>
  );
}

function Card({ w, onDelete }) {
  return (
    <div className="card relative flex flex-col p-5 transition hover:border-brand/50 hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <Link to={`/w/${w.id}${w.mastery === null ? "" : "/progress"}`} className="font-semibold text-ink after:absolute after:inset-0 after:rounded-xl">{w.name}</Link>
          {w.is_sample && <div className="mt-0.5 text-xs text-muted">Sample course</div>}
        </div>
        <DeleteButton what={`“${w.name}”`} onDelete={onDelete} />
      </div>
      <div className="mt-5 flex items-baseline gap-2">
        <span className="text-2xl font-semibold tracking-tight text-ink">{w.mastery === null ? "–" : `${w.mastery}%`}</span>
        <span className="text-xs text-muted">{w.mastery === null ? "Take a quiz to see your level" : "average mastery"}</span>
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-soft"><div className="h-full rounded-full bg-brand" style={{ width: `${w.mastery ?? 0}%` }} /></div>
      <p className="mt-4 text-xs text-muted">{w.documents} {w.documents === 1 ? "document" : "documents"} · {w.quizzes} {w.quizzes === 1 ? "quiz" : "quizzes"}</p>
      <p className="mt-3 flex items-center gap-1 text-sm font-medium text-brand-ink">{w.weakest ? `Practise ${w.weakest.toLowerCase()}` : "Open"} <ArrowRight size={14} /></p>
    </div>
  );
}

export default function Dashboard() {
  const { user } = useSession();
  const { data, setData, error } = useLoad("/workspaces/");
  const [creating, setCreating] = useState(false);
  return (
    <>
      <PageHead title={user.is_guest ? "Your workspaces" : `Welcome, ${user.name}`} sub="Each workspace keeps its own material, quizzes and progress.">
        <button className="btn btn-primary" onClick={() => setCreating(true)}><Plus size={16} /> New workspace</button>
      </PageHead>
      {creating && <NewWorkspace onClose={() => setCreating(false)} />}
      <ErrorNote>{error}</ErrorNote>
      {!data && !error && <Loading />}
      {data?.length === 0 && <Empty icon={FolderPlus} title="No workspaces yet">Create one for any subject and the agents build a course on it. Upload a document later if you want answers with sources.</Empty>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((w) => (
          <Card key={w.id} w={w} onDelete={async () => {
            await api.del(`/workspaces/${w.id}`);
            setData(data.filter((x) => x.id !== w.id));
          }} />
        ))}
      </div>
    </>
  );
}
