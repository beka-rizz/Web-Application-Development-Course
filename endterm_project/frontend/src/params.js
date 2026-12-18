export function setQuery(params, setParams, patch, resetPage = false) {
  const next = new URLSearchParams(params);
  if (resetPage) next.delete("page");
  Object.entries(patch).forEach(([key, value]) => {
    if (value === "" || value == null) next.delete(key);
    else next.set(key, String(value));
  });
  setParams(next);
}

export function safeNext(value) {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.includes("\\")) {
    return "/habits";
  }
  if (value.startsWith("/login") || value.startsWith("/signup")) return "/habits";
  return value;
}
