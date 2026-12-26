const API_BASE = "/api/auth";
const CSRF_HEADER = "X-CSRFToken";

function readCsrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

async function request(path, body, { method = "GET", authenticated = false } = {}) {
  const headers = {};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  // Mutating requests authenticated by the session cookie must carry the CSRF
  // token, which is read from the (non-httpOnly) csrftoken cookie set on login.
  const mutating = method !== "GET" && method !== "HEAD";
  if (mutating) {
    const csrf = readCsrfToken();
    if (csrf) {
      headers[CSRF_HEADER] = csrf;
    }
  }

  const res = await fetch(`${API_BASE}/${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    credentials: "include",
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message = data.detail || data.message || res.statusText;
    const error = new Error(message);
    error.status = res.status;
    error.data = data;
    throw error;
  }
  return data;
}

export function register(payload) {
  return request("register", payload);
}

export function login(payload) {
  return request("login", payload);
}

export function logout() {
  return request("logout", {}, { authenticated: true });
}

export function confirmEmail(token) {
  return request("confirm-email", { token });
}

export function fetchMe() {
  return request("me", undefined, { authenticated: true });
}
