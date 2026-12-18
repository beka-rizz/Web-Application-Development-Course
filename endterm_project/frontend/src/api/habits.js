import { pickQuery, request, toQuery } from "./client.js";

const KEYS = ["q", "category_id", "visibility", "checked", "sort", "order", "page", "page_size", "as_of"];

export function fetchHabits(source) {
  const query = pickQuery(source, KEYS, { page: "1", page_size: "8" });
  return request(`/habits${toQuery(query)}`);
}

export function fetchHabit(id, asOf) {
  const query = new URLSearchParams();
  if (asOf) query.set("as_of", asOf);
  return request(`/habits/${id}${toQuery(query)}`);
}

export function createHabit(body, asOf) {
  const query = new URLSearchParams();
  if (asOf) query.set("as_of", asOf);
  return request(`/habits${toQuery(query)}`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function updateHabit(id, body, asOf) {
  const query = new URLSearchParams();
  if (asOf) query.set("as_of", asOf);
  return request(`/habits/${id}${toQuery(query)}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function deleteHabit(id) {
  return request(`/habits/${id}`, { method: "DELETE" });
}

export function fetchStats(id, asOf) {
  const query = new URLSearchParams();
  if (asOf) query.set("as_of", asOf);
  return request(`/habits/${id}/stats${toQuery(query)}`);
}
