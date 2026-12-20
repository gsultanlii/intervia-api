const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export const getToken = () => localStorage.getItem("token");
export const setToken = (t) => localStorage.setItem("token", t);
export const clearToken = () => localStorage.removeItem("token");

export async function api(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload;
  if (form) {
    payload = form;
  } else if (body) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body: payload });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }
  const json = await res.json().catch(() => null);
  if (!res.ok || json?.success === false) {
    const msg =
      json?.error?.message ||
      (Array.isArray(json?.detail) ? json.detail[0]?.msg : null) ||
      "Something went wrong.";
    const err = new Error(msg);
    err.code = json?.error?.code;
    throw err;
  }
  return json?.data ?? json;
}

export function pickToken(data) {
  return data?.token || data?.access_token || data?.accessToken || data?.jwt;
}

export async function transcribeAudio(blob) {
  const form = new FormData();
  form.append("file", blob, "answer");
  const data = await api("/api/v1/transcribe", { method: "POST", form });
  return data.text;
}
