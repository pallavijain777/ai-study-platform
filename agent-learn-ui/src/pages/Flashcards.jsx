import { Check, Layers, RotateCcw, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { DeleteButton, Empty, ErrorNote, Loading, PageHead, TopicForm, useLoad } from "../components/ui";
import { api } from "../lib/api";
import { useSession } from "../lib/session";

/** Cards you don't know come back at the end until you know them all. */
function Study({ deck }) {
  const [pile, setPile] = useState(deck.cards);
  const [turn, setTurn] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const card = pile[0];
  const known = deck.cards.length - pile.length;
  const answer = (knew) => {
    setFlipped(false);
    setTurn(turn + 1);
    setPile(knew ? pile.slice(1) : [...pile.slice(1), card]);
  };
  useEffect(() => {
    const key = (e) => {
      if (!card || e.target.closest("input, textarea, dialog, a")) return;
      if (e.key === " " && !e.target.closest("button")) {
        e.preventDefault();
        setFlipped((f) => !f);
      }
      if (flipped && e.key === "ArrowRight") answer(true);
      if (flipped && e.key === "ArrowLeft") answer(false);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  return (
    <div className="mx-auto max-w-xl">
      <div className="mb-3 flex items-center gap-3 text-xs text-muted">
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-line"><div className="h-full rounded-full bg-brand transition-all" style={{ width: `${(100 * known) / deck.cards.length}%` }} /></div>
        {known} of {deck.cards.length} known
      </div>
      {card ? (
        <>
          <button key={turn} onClick={() => setFlipped(!flipped)} aria-label={flipped ? `Answer: ${card.back}` : `${card.front}. Show the answer`} className="flip block h-64 w-full text-center">
            <span className={`flip-inner block ${flipped ? "on" : ""}`}>
              <span className="flip-face card flex flex-col items-center justify-center p-8">
                <span className="label">{card.topic}</span>
                <span className="mt-3 text-xl font-semibold text-ink">{card.front}</span>
                <span className="mt-5 text-xs text-muted">Click to see the answer</span>
              </span>
              <span className="flip-face flip-back flex flex-col items-center justify-center rounded-xl bg-navy p-8 text-lg leading-relaxed text-white">{card.back}</span>
            </span>
          </button>
          <div className={`mt-4 grid grid-cols-2 gap-3 ${flipped ? "" : "invisible"}`}>
            <button className="btn btn-ghost" onClick={() => answer(false)}><X size={16} className="text-bad" /> Still learning</button>
            <button className="btn btn-ghost" onClick={() => answer(true)}><Check size={16} className="text-ok" /> I knew it</button>
          </div>
        </>
      ) : (
        <div className="card grid h-64 place-content-center place-items-center gap-4 text-center">
          <p className="text-lg font-semibold text-ink">You know all {deck.cards.length} cards</p>
          <button className="btn btn-ghost" onClick={() => setPile(deck.cards)}><RotateCcw size={15} /> Go again</button>
        </div>
      )}
    </div>
  );
}

export default function Flashcards() {
  const { wid } = useParams();
  const { ai } = useSession();
  const { data, setData, error } = useLoad(`/workspaces/${wid}/decks`);
  const [openId, setOpenId] = useState(null);
  const deck = data?.find((d) => d.id === openId) || data?.[0];
  return (
    <>
      <PageHead title="Flashcards" sub="Cards you miss come back until you know them." />
      {ai && data && (
        <div className="mb-6 max-w-xl">
          <TopicForm placeholder="Make flashcards on…" button="Make cards" path={`/workspaces/${wid}/decks`} onCreated={(d) => { setData([d, ...data]); setOpenId(d.id); }} />
        </div>
      )}
      <ErrorNote>{error}</ErrorNote>
      {!data && !error && <Loading />}
      {data?.length === 0 && <Empty icon={Layers} title="No flashcards yet">Upload a document in Materials to get started.</Empty>}
      {deck && (
        <>
          <div className="mb-8 flex flex-wrap items-center gap-2">
            {data.map((d) => (
              <button key={d.id} onClick={() => setOpenId(d.id)} className={`rounded-full border px-3.5 py-1.5 text-sm ${d.id === deck.id ? "border-brand bg-brand/10 font-medium text-brand-ink" : "border-line bg-surface hover:bg-soft"}`}>{d.title}</button>
            ))}
            <DeleteButton what={`“${deck.title}”`} onDelete={async () => {
              await api.del(`/decks/${deck.id}`);
              setData(data.filter((x) => x.id !== deck.id));
            }} />
          </div>
          <Study key={deck.id} deck={deck} />
        </>
      )}
    </>
  );
}
