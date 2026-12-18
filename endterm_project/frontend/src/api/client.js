export async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method: options.method || "GET",
      credentials: "include",
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
      body: options.body,
    });
  } catch {
    const error = new Error("Could not reach the API.");
    error.status = 0;
    throw error;
  }

  if (response.status === 204) return null;

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || `Request failed (${response.status})`);
    error.status = response.status;
    if (response.status === 401 && !options.quiet401) {
      window.dispatchEvent(new CustomEvent("streakline:unauthorized"));
    }
    throw error;
  }
  return data;
}

export function toQuery(params) {
  const incoming = params instanceof URLSearchParams ? params : new URLSearchParams();
  if (!(params instanceof URLSearchParams) && params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") incoming.set(key, String(value));
    });
  }
  const query = incoming.toString();
  return query ? `?${query}` : "";
}

export function pickQuery(source, keys, defaults = {}) {
  const incoming = source instanceof URLSearchParams ? source : new URLSearchParams(source || "");
  const query = new URLSearchParams();
  Object.entries(defaults).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") query.set(key, String(value));
  });
  keys.forEach((key) => {
    const value = incoming.get(key);
    if (value) query.set(key, value);
  });
  return query;
}
