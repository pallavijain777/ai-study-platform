const KEY = "agent-learn-token";
export const token = {
  get: () => localStorage.getItem(KEY),
  set: (t) => (t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY)),
};

async function send(method, path, body) {
  const isForm = body instanceof FormData;
  const headers = {};
  if (token.get()) headers.Authorization = `Bearer ${token.get()}`;
  if (body && !isForm) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body && !isForm ? JSON.stringify(body) : body });
  } catch {
    throw new Error("Can't reach the server. Check your connection and try again.");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    if (res.status === 401) {
      token.set(null);
      window.dispatchEvent(new Event("signed-out"));
    }
    throw Object.assign(new Error(data.error || "Something went wrong. Please try again."), { status: res.status, code: data.code });
  }
  return res;
}

const json = (...args) => send(...args).then((r) => r.json());
export const api = {
  get: (path) => json("GET", path),
  post: (path, body) => json("POST", path, body ?? {}),
  del: (path) => json("DELETE", path),
};

/** Reads a streamed reply, one JSON event per line. Throws if the server reports an error event. */
export async function stream(path, body, onEvent) {
  const reader = (await send("POST", path, body ?? {})).body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let last = null;
  for (;;) {
    const { done, value } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines.filter(Boolean)) {
      last = JSON.parse(line);
      if (last.type === "error") throw Object.assign(new Error(last.error), { code: last.code });
      onEvent(last);
    }
    if (done) break;
  }
  if (last?.type !== "done") throw new Error("The connection dropped. Please try again.");
  return last;
}

export function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob);
  Object.assign(document.createElement("a"), { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export const download = async (path, name) => saveBlob(await (await send("GET", path)).blob(), name);
