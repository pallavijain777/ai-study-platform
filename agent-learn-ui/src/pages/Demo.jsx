import { useEffect, useRef } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ErrorNote, Loading } from "../components/ui";
import { useDemo, useSession } from "../lib/session";

/** Links from pallavijain.com/agentlearn/ land here and go straight into a course: /demo/training, /demo/school or /demo/upload. */
export default function Demo() {
  const { loading } = useSession();
  const { course } = useParams();
  const { start, error } = useDemo(useNavigate(), course, true);
  const started = useRef(false);
  useEffect(() => {
    if (loading || started.current) return;
    started.current = true; // only one guest account per visit
    start();
  }, [loading]);
  if (!error) return <Loading full />;
  return (
    <div className="mx-auto max-w-md px-6 py-24">
      <ErrorNote>{error}</ErrorNote>
      <Link to="/" className="btn btn-ghost mt-4">Go to the home page</Link>
    </div>
  );
}
