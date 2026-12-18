import { pickQuery, request, toQuery } from "./client.js";

const KEYS = ["q", "sort", "order", "page", "page_size"];

export function fetchCategories(source) {
  const query = pickQuery(source, KEYS, { page: "1", page_size: "8", sort: "name", order: "asc" });
  return request(`/categories${toQuery(query)}`);
}

export function fetchCategory(id) {
  return request(`/categories/${id}`);
}

export function createCategory(body) {
  return request("/categories", { method: "POST", body: JSON.stringify(body) });
}

export function updateCategory(id, body) {
  return request(`/categories/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}

export function deleteCategory(id) {
  return request(`/categories/${id}`, { method: "DELETE" });
}
