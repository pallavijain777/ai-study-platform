import { ArrowRight, BarChart3, FileText, GraduationCap, Layers, ListChecks, NotebookPen, RefreshCw, ShieldCheck, Target, Upload, Users, Waypoints } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { AgentMap, StepList } from "../components/AgentFlow";
import { Brand, ErrorNote, HireLink, Spinner, ThemeToggle } from "../components/ui";
import { useDemo, useSession } from "../lib/session";

const FEATURES = [
  [Upload, "A course from one upload", "Drop in a PDF, Word file or photo. The agents write the notes, flashcards, mind map and first quiz."],
  [Target, "Quizzes that adapt", "The next quiz focuses on the topics each learner gets wrong, at the right difficulty, with every answer explained."],
  [Waypoints, "Agents you can watch", "See which agent takes each question, what it does and how long every step takes."],
  [BarChart3, "Progress at a glance", "Mastery by topic, score trend and a clear next step after every quiz."],
  [FileText, "Answers from your material", "The documents agent answers from what you uploaded and cites the passages it used."],
  [ShieldCheck, "Private, with a cost limit", "Every learner's data is kept separate, and a daily cap keeps AI spending under control."],
];
const STEPS = [
  [Upload, "Upload", "Add a document or name a topic."],
  [NotebookPen, "Learn", "Read the notes, flip the cards, ask the tutor."],
  [ListChecks, "Test", "Take a short quiz with explained answers."],
  [RefreshCw, "Adapt", "Weak topics come back until they're strong."],
];
const USES = [
  [Users, "Employee training", "Turn policies and manuals into onboarding and compliance courses with scored quizzes.", "training", "Open the security course"],
  [GraduationCap, "Schools and tutors", "Give each student a patient tutor and practice that targets their weak topics.", "school", "Open the biology course"],
  [Layers, "Course creators", "Turn existing content into revision material, ready to check and share."],
];
const MOCK = [
  { id: "1", agent: "router", label: "Choosing the right agent", detail: "quiz", status: "done" },
  { id: "2", agent: "quiz", label: "Writing 5 questions", status: "running" },
];

function DemoButton({ course = "training", className = "btn btn-primary", children = "Try the training demo" }) {
  const { start, busy, error } = useDemo(useNavigate(), course);
  return (
    <div>
      <button className={className} onClick={start} disabled={busy}>{busy && <Spinner />} {children} {!busy && <ArrowRight size={16} />}</button>
      {error && <div className="mt-2"><ErrorNote>{error}</ErrorNote></div>}
    </div>
  );
}

function Mock() {
  return (
    <div className="card overflow-hidden shadow-xl shadow-ink/5" aria-hidden>
      <div className="flex items-center gap-1.5 border-b border-line bg-soft px-4 py-2.5">
        {[1, 2, 3].map((i) => <span key={i} className="h-2.5 w-2.5 rounded-full bg-line" />)}
        <span className="ml-3 text-xs text-muted">Security Onboarding · Tutor</span>
        <span className="label ml-auto !text-[10px]">Illustration</span>
      </div>
      <div className="p-5">
        <div className="ml-auto w-fit rounded-xl rounded-br-sm bg-navy px-3.5 py-2 text-[13px] text-white">Quiz me on phishing</div>
        <div className="mt-5"><AgentMap steps={MOCK} /></div>
        <div className="mt-5 border-t border-line pt-4"><StepList steps={MOCK} /></div>
      </div>
    </div>
  );
}

export default function Landing() {
  const { user } = useSession();
  return (
    <div className="bg-surface">
      <header className="sticky top-0 z-30 border-b border-line bg-surface/85 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <Brand />
          <nav className="hidden items-center gap-7 text-sm md:flex">
            <a href="#features" className="hover:text-ink">Features</a>
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#uses" className="hover:text-ink">Who it's for</a>
            <a href="https://pallavijain.com" className="hover:text-ink">About the builder</a>
            <HireLink className="hover:text-ink">Hire me</HireLink>
          </nav>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link to={user ? "/app" : "/login"} className="btn btn-ghost">{user ? "Open app" : "Sign in"}</Link>
          </div>
        </div>
      </header>

      <section className="relative overflow-hidden border-b border-line">
        <div className="grid-bg absolute inset-0 [mask-image:linear-gradient(to_bottom,black,transparent)]" />
        <div className="relative mx-auto grid max-w-6xl items-center gap-12 px-6 py-16 lg:grid-cols-[1.1fr_1fr] lg:py-20">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium"><Waypoints size={13} className="text-brand" /> AI training and learning platform</span>
            <h1 className="mt-5 text-4xl font-semibold leading-[1.12] tracking-tight text-ink sm:text-[42px]">Turn any document into a course that adapts.</h1>
            <p className="mt-5 max-w-lg text-[17px] leading-relaxed">A team of AI agents teaches your material, tests each learner, and gives them more practice on exactly what they got wrong.</p>
            <div className="mt-8 flex flex-wrap gap-3"><DemoButton /><DemoButton course="school" className="btn btn-ghost">Try as a student</DemoButton></div>
            <p className="mt-4 text-xs text-muted">Each demo opens a ready-made course. No signup needed, or <Link to="/signup" className="font-medium text-ink hover:underline">create a free account</Link>.</p>
          </div>
          <Mock />
        </div>
      </section>

      <section id="features" className="mx-auto max-w-6xl scroll-mt-16 px-6 py-20">
        <h2 className="max-w-xl text-2xl font-semibold tracking-tight text-ink">Teaching, testing and follow-up in one place</h2>
        <div className="mt-10 grid gap-x-10 gap-y-10 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(([Icon, title, body]) => (
            <div key={title}>
              <span className="grid h-10 w-10 place-items-center rounded-lg bg-brand/10 text-brand-ink"><Icon size={19} /></span>
              <h3 className="mt-4 font-semibold text-ink">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed">{body}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="scroll-mt-16 bg-navy text-white">
        <div className="mx-auto max-w-6xl px-6 py-16">
          <h2 className="text-2xl font-semibold tracking-tight">How it works</h2>
          <ol className="mt-9 grid gap-8 sm:grid-cols-2 md:grid-cols-4">
            {STEPS.map(([Icon, title, body], i) => (
              <li key={title}>
                <span className="grid h-9 w-9 place-items-center rounded-lg bg-white/10"><Icon size={17} /></span>
                <h3 className="mt-4 font-semibold">{i + 1}. {title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-white/75">{body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="uses" className="mx-auto max-w-6xl scroll-mt-16 px-6 py-20">
        <h2 className="text-2xl font-semibold tracking-tight text-ink">Who it's for</h2>
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {USES.map(([Icon, title, body, course, label]) => (
            <div key={title} className="card p-6">
              <Icon size={20} className="text-brand" />
              <h3 className="mt-4 font-semibold text-ink">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed">{body}</p>
              {course && <div className="mt-4"><DemoButton course={course} className="inline-flex items-center gap-1.5 text-sm font-medium text-brand-ink hover:underline">{label}</DemoButton></div>}
            </div>
          ))}
        </div>
        <div className="mt-12 flex flex-wrap items-center justify-between gap-6 rounded-xl border border-line bg-paper p-8">
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-ink">See it work in one click</h2>
            <p className="mt-1 text-sm">Open a security course made from a company policy, and take an adaptive quiz.</p>
          </div>
          <DemoButton />
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-8 text-xs text-muted">
          <Brand />
          <p>Built by <a href="https://pallavijain.com" className="font-medium text-ink hover:underline">Pallavi Jain</a>, AI Architect &amp; Engineer, with Claude, LangGraph, Flask and React. <HireLink /></p>
        </div>
      </footer>
    </div>
  );
}
