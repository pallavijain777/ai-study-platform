import { Component, lazy, Suspense, useEffect } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import Shell from "./components/Shell";
import { Loading } from "./components/ui";
import { useSession } from "./lib/session";
import { Login, Signup, Verify } from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import Demo from "./pages/Demo";
import Landing from "./pages/Landing";

const Tutor = lazy(() => import("./pages/Tutor"));
const Materials = lazy(() => import("./pages/Materials"));
const Notes = lazy(() => import("./pages/Notes"));
const Flashcards = lazy(() => import("./pages/Flashcards"));
const MindMaps = lazy(() => import("./pages/MindMaps"));
const Quizzes = lazy(() => import("./pages/Quizzes"));
const Quiz = lazy(() => import("./pages/Quiz"));
const Progress = lazy(() => import("./pages/Progress"));

/** Shows a message instead of a blank page if something on it crashes. */
class CatchErrors extends Component {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="grid place-items-center px-6 py-24 text-center">
        <h1 className="text-lg font-semibold text-ink">This page didn't load properly</h1>
        <p className="mt-1 text-sm">Your saved work is safe. Reload to try again.</p>
        <button className="btn btn-primary mt-5" onClick={() => window.location.reload()}>Reload page</button>
      </div>
    );
  }
}

function SignedIn() {
  const { user, loading } = useSession();
  const { pathname } = useLocation();
  if (loading) return <Loading full />;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <Shell>
      {/* The key starts each page fresh, so one workspace's chat never shows up in another */}
      <CatchErrors key={pathname}>
        <Suspense fallback={<Loading />}>
          <Outlet />
        </Suspense>
      </CatchErrors>
    </Shell>
  );
}

export default function App() {
  const { pathname } = useLocation();
  useEffect(() => {
    // Braces matter: scrollTo returns a promise in newer Chrome, and React would treat it as a cleanup function.
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/demo/:course" element={<Demo />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route path="/verify" element={<Verify />} />
      <Route element={<SignedIn />}>
        <Route path="/app" element={<Dashboard />} />
        <Route path="/w/:wid" element={<Tutor />} />
        <Route path="/w/:wid/materials" element={<Materials />} />
        <Route path="/w/:wid/notes" element={<Notes />} />
        <Route path="/w/:wid/flashcards" element={<Flashcards />} />
        <Route path="/w/:wid/mindmaps" element={<MindMaps />} />
        <Route path="/w/:wid/quizzes" element={<Quizzes />} />
        <Route path="/w/:wid/quizzes/:qid" element={<Quiz />} />
        <Route path="/w/:wid/progress" element={<Progress />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
