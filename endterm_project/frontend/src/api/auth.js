import { request } from "./client.js";

export async function signup(body) {
  const data = await request("/auth/signup", {
    method: "POST",
    body: JSON.stringify(body),
  });
  return data.user;
}

export async function login(body) {
  const data = await request("/auth/login", {
    method: "POST",
    body: JSON.stringify(body),
    quiet401: true,
  });
  return data.user;
}

export function logout() {
  return request("/auth/logout", { method: "POST" });
}

export function fetchCurrentUser() {
  return request("/auth/me", { quiet401: true });
}

export function updateAccount(body) {
  return request("/auth/me", {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}
