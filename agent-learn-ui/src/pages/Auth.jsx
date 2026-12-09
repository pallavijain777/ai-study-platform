import { CheckCircle2 } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Brand, ErrorNote, Spinner, ThemeToggle } from "../components/ui";
import { useDemo, useSession } from "../lib/session";

const POINTS = [
  "Turn one document into notes, flashcards, a mind map and a quiz",
  "Quizzes that focus on what each learner gets wrong",
  "Watch the AI agents work, step by step",
];

function Layout({ title, sub, children }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[2fr_3fr]">
      <section className="relative hidden overflow-hidden bg-navy p-12 text-white lg:flex lg:flex-col">
        <div className="grid-bg absolute inset-0 opacity-60" />
        <div className="relative"><Brand dark /></div>
        <div className="relative my-auto max-w-md">
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">Learning that adapts to the learner.</h2>
          <ul className="mt-8 space-y-4 text-[15px] text-white/85">
            {POINTS.map((p) => <li key={p} className="flex gap-3"><CheckCircle2 size={20} className="mt-0.5 shrink-0 text-blue-300" />{p}</li>)}
          </ul>
        </div>
        <p className="relative text-xs text-white/60">A portfolio product by Pallavi Jain, AI Architect &amp; Engineer.</p>
      </section>
      <section className="relative flex items-center justify-center bg-surface px-6 py-12">
        <ThemeToggle className="absolute right-4 top-4" />
        <div className="w-full max-w-sm">
          <div className="mb-8 lg:hidden"><Brand /></div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">{title}</h1>
          <p className="mt-1.5 text-sm text-muted">{sub}</p>
          {children}
        </div>
      </section>
    </div>
  );
}

function Form({ fields, button, onSubmit }) {
  const [values, setValues] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onSubmit(values);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };
  return (
    <form onSubmit={submit} className="mt-8 space-y-4">
      {fields.map(({ label, hint, ...input }) => (
        <label key={input.name} className="block">
          <span className="mb-1.5 block text-sm font-medium text-ink">{label}</span>
          <input className="field" required {...input} value={values[input.name] || ""} onChange={(e) => setValues({ ...values, [input.name]: e.target.value })} />
          {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
        </label>
      ))}
      <ErrorNote>{error}</ErrorNote>
      <button disabled={busy} className="btn btn-primary w-full">{busy && <Spinner />} {button}</button>
    </form>
  );
}

function DemoLine() {
  const { start, busy, error } = useDemo(useNavigate());
  return (
    <div className="mt-2 text-sm text-muted">
      Just looking? <button onClick={start} disabled={busy} className="font-semibold text-brand-ink hover:underline">{busy ? "Opening…" : "Try it without an account"}</button>
      {error && <div className="mt-2"><ErrorNote>{error}</ErrorNote></div>}
    </div>
  );
}

const EMAIL = { name: "email", label: "Email", type: "email", autoComplete: "email" };

export function Login() {
  const { user, signIn } = useSession();
  if (user && !user.is_guest) return <Navigate to="/app" replace />;
  return (
    <Layout title="Welcome back" sub="Sign in to continue learning.">
      <Form
        button="Sign in"
        onSubmit={(v) => signIn("login", v)}
        fields={[EMAIL, { name: "password", label: "Password", type: "password", autoComplete: "current-password" }]}
      />
      <p className="mt-8 text-sm text-muted">New here? <Link to="/signup" className="font-semibold text-brand-ink hover:underline">Create a free account</Link></p>
      <DemoLine />
    </Layout>
  );
}

export function Signup() {
  const { user, signIn } = useSession();
  const navigate = useNavigate();
  if (user && !user.is_guest) return <Navigate to="/app" replace />;
  const submit = async (v) => {
    const res = await signIn("signup", v);
    if (res.verify) navigate("/verify", { state: { email: v.email } });
  };
  return (
    <Layout title="Create your account" sub="Free. It comes with a sample course to explore.">
      <Form
        button="Create account"
        onSubmit={submit}
        fields={[
          { name: "name", label: "Name", autoComplete: "name", maxLength: 80 },
          EMAIL,
          { name: "password", label: "Password", type: "password", autoComplete: "new-password", minLength: 8, hint: "At least 8 characters" },
        ]}
      />
      <p className="mt-8 text-sm text-muted">Already have an account? <Link to="/login" className="font-semibold text-brand-ink hover:underline">Sign in</Link></p>
    </Layout>
  );
}

export function Verify() {
  const { user, signIn } = useSession();
  const email = useLocation().state?.email;
  if (user && !user.is_guest) return <Navigate to="/app" replace />;
  if (!email) return <Navigate to="/signup" replace />;
  return (
    <Layout title="Check your email" sub={`We sent a 6-digit code to ${email}.`}>
      <Form
        button="Verify"
        onSubmit={(v) => signIn("verify", { ...v, email })}
        fields={[{ name: "code", label: "Code", inputMode: "numeric", autoComplete: "one-time-code", maxLength: 6 }]}
      />
      <p className="mt-8 text-sm text-muted">No email? Check spam, or <Link to="/signup" className="font-semibold text-brand-ink hover:underline">sign up again</Link>.</p>
    </Layout>
  );
}
