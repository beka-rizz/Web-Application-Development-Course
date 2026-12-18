import { pickQuery, request, toQuery } from "./client.js";

const KEYS = ["q", "from", "to", "sort", "order", "page", "page_size"];

export function fetchCheckins(habitId, source) {
  const query = pickQuery(source, KEYS, { page: "1", page_size: "8" });
  return request(`/habits/${habitId}/checkins${toQuery(query)}`);
}

export function createCheckin(habitId, body) {
  return request(`/habits/${habitId}/checkins`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function updateCheckin(habitId, checkinId, body) {
  return request(`/habits/${habitId}/checkins/${checkinId}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function deleteCheckin(habitId, checkinId) {
  return request(`/habits/${habitId}/checkins/${checkinId}`, { method: "DELETE" });
}
