import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, token } from "./api";

const Session = createContext(null);
export const useSession = () => useContext(Session);

export function SessionProvider({ children }) {
  const [state, setState] = useState({ loading: !!token.get(), user: null, ai: false, web: false });

  const refresh = useCallback(async () => {
    const me = await api.get("/auth/me");
    setState({ loading: false, user: me.user, ai: me.ai_enabled, web: me.web_enabled });
  }, []);

  useEffect(() => {
    if (token.get()) refresh().catch(() => setState({ loading: false, user: null }));
    const out = () => setState({ loading: false, user: null });
    window.addEventListener("signed-out", out);
    return () => window.removeEventListener("signed-out", out);
  }, [refresh]);

  const signIn = async (path, body) => {
    const res = await api.post(`/auth/${path}`, body);
    if (res.token) {
      token.set(res.token);
      await refresh();
    }
    return res;
  };
  const signOut = () => {
    token.set(null);
    setState({ loading: false, user: null });
  };
  return <Session.Provider value={{ ...state, signIn, signOut }}>{children}</Session.Provider>;
}

/** Opens a sample course ("training" or "school"), as a guest when nobody is signed in. */
export function useDemo(navigate, course = "training", replace = false) {
  const { user, signIn } = useSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const start = async () => {
    setBusy(true);
    setError("");
    try {
      if (!user) await signIn("demo");
      if (!["training", "school"].includes(course)) return navigate("/app", { replace: true }); // to upload their own file
      const sample = await api.post(`/workspaces/samples/${course}`);
      navigate(`/w/${sample.id}/progress`, { replace });
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };
  return { start, busy, error };
}
