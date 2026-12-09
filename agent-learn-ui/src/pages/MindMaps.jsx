import { Network } from "lucide-react";
import { useLayoutEffect, useMemo, useRef, useState } from "react";
import Tree from "react-d3-tree";
import { useParams, useSearchParams } from "react-router-dom";
import { DeleteButton, Empty, ErrorNote, Loading, PageHead, TopicForm, useLoad } from "../components/ui";
import { api } from "../lib/api";
import { useSession } from "../lib/session";

const GAP_X = 230;
const GAP_Y = 38;
const convert = (n) => ({ name: n.label, children: n.children?.map(convert) || [] });
const leaves = (n) => (n.children?.length ? n.children.reduce((sum, c) => sum + leaves(c), 0) : 1);
const depth = (n) => 1 + Math.max(0, ...(n.children || []).map(depth));

function Node({ nodeDatum, toggleNode }) {
  const level = nodeDatum.__rd3t.depth;
  const label = nodeDatum.name.length > 26 ? `${nodeDatum.name.slice(0, 25)}…` : nodeDatum.name;
  const width = Math.max(64, label.length * 7.4 + 26);
  const [fill, text, stroke] =
    level === 0 ? ["#0b1f3a", "#ffffff", "#24304a"] : level === 1 ? ["#2563eb", "#ffffff", "#2563eb"] : ["var(--color-surface)", "var(--color-ink)", "var(--color-line)"];
  const children = nodeDatum.children?.length;
  return (
    <g onClick={toggleNode} style={{ cursor: children ? "pointer" : "default" }}>
      <title>{nodeDatum.name}</title>
      <rect x={0} y={-16} width={width} height={32} rx={8} style={{ fill, stroke }} strokeWidth={1.2} />
      <text x={width / 2} dy="0.34em" textAnchor="middle" strokeWidth={0} style={{ fill: text, fontSize: 13, fontWeight: level < 2 ? 600 : 500 }}>{label}</text>
      {nodeDatum.__rd3t.collapsed && children ? <text x={width + 7} dy="0.34em" strokeWidth={0} style={{ fill: "var(--color-muted)", fontSize: 12 }}>+{children}</text> : null}
    </g>
  );
}

function Canvas({ map }) {
  const box = useRef(null);
  const [size, setSize] = useState(null);
  const data = useMemo(() => convert(map.tree), [map]);
  useLayoutEffect(() => {
    const { width, height } = box.current.getBoundingClientRect();
    setSize({ width, height });
  }, []);
  // Start zoomed so the whole map fits
  const zoom = size && Math.max(0.45, Math.min(1, (size.width - 40) / (depth(map.tree) * GAP_X), (size.height - 40) / (leaves(map.tree) * GAP_Y)));
  return (
    <div ref={box} className="card h-[max(480px,calc(100vh-15rem))] overflow-hidden">
      {size && (
        <Tree
          data={data} orientation="horizontal" pathFunc="step" zoomable collapsible zoom={zoom} scaleExtent={{ min: 0.3, max: 2 }}
          translate={{ x: 24, y: size.height / 2 }} nodeSize={{ x: GAP_X, y: GAP_Y }} separation={{ siblings: 1, nonSiblings: 1.15 }}
          pathClassFunc={() => "mind-link"} renderCustomNodeElement={(p) => <Node {...p} />}
        />
      )}
    </div>
  );
}

export default function MindMaps() {
  const { wid } = useParams();
  const { ai } = useSession();
  const [params, setParams] = useSearchParams();
  const { data, setData, error } = useLoad(`/workspaces/${wid}/mindmaps`);
  const open = data?.find((m) => String(m.id) === params.get("open")) || data?.[0];
  return (
    <>
      <PageHead title="Mind maps" sub="Drag to move, scroll to zoom, and click a branch to fold it." />
      {ai && data && (
        <div className="mb-6 max-w-xl">
          <TopicForm placeholder="Draw a mind map of…" button="Draw it" path={`/workspaces/${wid}/mindmaps`} onCreated={(m) => { setData([m, ...data]); setParams({ open: m.id }); }} />
        </div>
      )}
      <ErrorNote>{error}</ErrorNote>
      {!data && !error && <Loading />}
      {data?.length === 0 && <Empty icon={Network} title="No mind maps yet">Upload a document in Materials to get started.</Empty>}
      {open && (
        <>
          <div className="mb-4 flex flex-wrap items-center gap-2">
            {data.map((m) => (
              <button key={m.id} onClick={() => setParams({ open: m.id })} className={`rounded-full border px-3.5 py-1.5 text-sm ${m.id === open.id ? "border-brand bg-brand/10 font-medium text-brand-ink" : "border-line bg-surface hover:bg-soft"}`}>{m.title}</button>
            ))}
            <DeleteButton what={`“${open.title}”`} onDelete={async () => {
              await api.del(`/mindmaps/${open.id}`);
              setData(data.filter((x) => x.id !== open.id));
              setParams({});
            }} />
          </div>
          <Canvas key={open.id} map={open} />
        </>
      )}
    </>
  );
}
