/**
 * Where the backend lives.
 * - NEXT_PUBLIC_API_URL, if set, wins.
 * - Local development (frontend on :3000) talks to the backend on :8000 of the same host.
 * - Otherwise (cloud mode: the backend serves the built frontend) everything is same-origin.
 */
function resolveApiUrl(): string {
  const env = process.env.NEXT_PUBLIC_API_URL;
  if (env) return env.replace(/\/$/, "");
  if (typeof window === "undefined") return "";
  const { protocol, hostname, port } = window.location;
  if (port === "3000") return `${protocol}//${hostname}:8000`;
  return "";
}

export function apiUrl(): string {
  return resolveApiUrl();
}

export function wsUrl(): string {
  const base = resolveApiUrl();
  if (base) return base.replace(/^http/, "ws") + "/ws";
  const { protocol, host } = window.location;
  return `${protocol === "https:" ? "wss" : "ws"}://${host}/ws`;
}

async function req<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${resolveApiUrl()}${path}`, {
    method,
    headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const j = await res.json();
      detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {}
    throw new Error(`${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  get: <T,>(p: string) => req<T>("GET", p),
  post: <T,>(p: string, b: unknown = {}) => req<T>("POST", p, b),
  patch: <T,>(p: string, b: unknown) => req<T>("PATCH", p, b),
  fileUrl: (path: string) => `${resolveApiUrl()}/api/files/${path}`,
};
