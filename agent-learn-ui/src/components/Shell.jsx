import { BarChart3, FolderOpen, Layers, LayoutGrid, ListChecks, LogOut, Menu, MessagesSquare, Network, NotebookPen, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { api } from "../lib/api";
import { useSession } from "../lib/session";
import { Brand, HireLink, ThemeToggle } from "./ui";

const TABS = [
  ["progress", "Progress", BarChart3],
  ["", "Tutor", MessagesSquare],
  ["materials", "Course builder", Sparkles],
  ["notes", "Notes", NotebookPen],
  ["flashcards", "Flashcards", Layers],
  ["mindmaps", "Mind maps", Network],
  ["quizzes", "Quizzes", ListChecks],
];
const item = (on) => `flex items-center gap-2.5 rounded-lg px-2.5 py-2 ${on ? "bg-brand/10 font-medium text-brand-ink" : "text-body hover:bg-soft"}`;

export default function Shell({ children }) {
  const { user, ai, signOut } = useSession();
  const { pathname } = useLocation();
  const [workspaces, setWorkspaces] = useState([]);
  const [open, setOpen] = useState(false);
  const wid = pathname.match(/^\/w\/(\d+)/)?.[1];
  const current = workspaces.find((w) => String(w.id) === wid);

  useEffect(() => {
    setOpen(false);
    api.get("/workspaces/").then(setWorkspaces).catch(() => {});
  }, [pathname]);

  const nav = (
    <nav className="flex h-full flex-col gap-6 overflow-y-auto px-3 py-4 text-sm">
      <div className="px-2"><Brand to="/app" /></div>
      <NavLink to="/app" className={({ isActive }) => item(isActive)}><LayoutGrid size={16} /> All workspaces</NavLink>
      {wid && (
        <div>
          <div className="label mb-1.5 truncate px-2.5">{current?.name || "This workspace"}</div>
          {TABS.map(([path, label, Icon]) => (
            <NavLink key={label} end={!path} to={`/w/${wid}${path && `/${path}`}`} className={({ isActive }) => item(isActive)}><Icon size={16} /> {label}</NavLink>
          ))}
        </div>
      )}
      {workspaces.some((w) => String(w.id) !== wid) && (
        <div>
          <div className="label mb-1.5 px-2.5">{wid ? "Other workspaces" : "Workspaces"}</div>
          {workspaces.filter((w) => String(w.id) !== wid).map((w) => (
            <Link key={w.id} to={`/w/${w.id}/progress`} className={item(false)}><FolderOpen size={16} className="shrink-0" /> <span className="truncate">{w.name}</span></Link>
          ))}
        </div>
      )}
      <div className="mt-auto space-y-3">
        <div className="px-2.5 text-xs">
          <p className="text-muted">Built by Pallavi Jain. Need an AI product like this?</p>
          <HireLink className="mt-1 font-semibold text-brand-ink hover:underline" />
        </div>
        {user.is_guest && (
          <div className="rounded-lg border border-line bg-soft p-3 text-xs">
            <div className="font-semibold text-ink">You're exploring as a guest</div>
            <p className="mt-1">This is your private copy. It's removed after about 2 days.</p>
            <Link to="/signup" className="mt-2 inline-block font-semibold text-brand-ink hover:underline">Create free account</Link>
          </div>
        )}
      </div>
    </nav>
  );

  return (
    <div className="flex min-h-screen">
      <aside className="no-print sticky top-0 hidden h-screen w-60 shrink-0 border-r border-line bg-surface lg:block">{nav}</aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 bg-surface shadow-xl">{nav}</aside>
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print sticky top-0 z-20 flex h-14 items-center gap-2 border-b border-line bg-surface/90 px-4 backdrop-blur sm:px-6">
          <button className="rounded-md p-1.5 hover:bg-soft lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={18} /></button>
          <span className="min-w-0 flex-1 truncate text-sm font-medium text-ink">{current?.name}</span>
          <span className="hidden items-center gap-1.5 text-xs text-muted sm:flex"><span className={`h-1.5 w-1.5 rounded-full ${ai ? "bg-ok" : "bg-warn"}`} />{ai ? "AI on" : "AI off: sample content only"}</span>
          <ThemeToggle />
          <span className="hidden max-w-32 truncate text-sm text-body sm:block">{user.name}</span>
          <button onClick={signOut} aria-label="Sign out" title="Sign out" className="grid h-9 w-9 place-items-center rounded-lg text-muted hover:bg-soft hover:text-ink"><LogOut size={17} /></button>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">{children}</main>
      </div>
    </div>
  );
}
