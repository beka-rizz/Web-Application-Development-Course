import { pickQuery, request, toQuery } from "./client.js";

const KEYS = ["q", "sort", "order", "page", "page_size", "as_of"];

export function fetchPublicHabits(source) {
  const query = pickQuery(source, KEYS, {
    page: "1",
    page_size: "8",
    sort: "current_streak",
    order: "desc",
  });
  return request(`/public/habits${toQuery(query)}`);
}

export function fetchPublicHabit(id, asOf) {
  const query = new URLSearchParams();
  if (asOf) query.set("as_of", asOf);
  return request(`/public/habits/${id}${toQuery(query)}`);
}

export function fetchSummary(asOf) {
  const query = new URLSearchParams();
  if (asOf) query.set("as_of", asOf);
  return request(`/summary${toQuery(query)}`);
}
