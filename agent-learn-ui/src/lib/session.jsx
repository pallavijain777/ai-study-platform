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

/** Opens the sample course as a guest, or goes straight there when already signed in. */
export function useDemo(navigate) {
  const { user, signIn } = useSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const start = async () => {
    setBusy(true);
    setError("");
    try {
      if (!user) await signIn("demo");
      const all = await api.get("/workspaces/");
      const sample = all.find((w) => w.is_sample);
      navigate(sample ? `/w/${sample.id}/progress` : "/app");
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  };
  return { start, busy, error };
}
