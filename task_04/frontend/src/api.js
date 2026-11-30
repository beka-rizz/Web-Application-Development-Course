export class ApiError extends Error {
  constructor(message, status, details) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

let readToken = () => localStorage.getItem("attendance_token");
let onUnauthorized = () => {};

export function configureApi({ getToken, unauthorized }) {
  readToken = getToken;
  onUnauthorized = unauthorized;
}

async function request(path, options = {}) {
  const token = readToken();
  const headers = { ...(options.headers || {}) };
  if (options.body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`/api${path}`, { ...options, headers });
  } catch {
    throw new ApiError("Could not reach the API.", 0);
  }

  if (response.status === 204) return null;

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new ApiError(
      data.error || `Request failed (${response.status})`,
      response.status,
      data.details,
    );
    const isAuthCall = path.startsWith("/auth/login") || path.startsWith("/auth/signup");
    if (response.status === 401 && token && !isAuthCall && readToken() === token) {
      onUnauthorized();
    }
    throw error;
  }
  return data;
}

export function listCourses() {
  return request("/courses");
}

export function listCourseStudents(courseId) {
  return request(`/courses/${courseId}/students`);
}

export function listCourseSessions(courseId) {
  return request(`/courses/${courseId}/sessions`);
}

export function listSessionAttendances(sessionId) {
  return request(`/sessions/${sessionId}/attendances`);
}

export function createSession(body) {
  return request("/sessions", { method: "POST", body: JSON.stringify(body) });
}

export function deleteSession(sessionId) {
  return request(`/sessions/${sessionId}`, { method: "DELETE" });
}

export function createAttendance(body) {
  return request("/attendances", { method: "POST", body: JSON.stringify(body) });
}

export function updateAttendance(attendanceId, body) {
  return request(`/attendances/${attendanceId}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function deleteAttendance(attendanceId) {
  return request(`/attendances/${attendanceId}`, { method: "DELETE" });
}

export function signup(body) {
  return request("/auth/signup", { method: "POST", body: JSON.stringify(body) });
}

export function login(body) {
  return request("/auth/login", { method: "POST", body: JSON.stringify(body) });
}

export function getMe() {
  return request("/auth/me");
}

export function updateUsername(username) {
  return request("/auth/me", { method: "PATCH", body: JSON.stringify({ username }) });
}

export function changePassword(body) {
  return request("/auth/me/password", { method: "PATCH", body: JSON.stringify(body) });
}

export function createProfile(body) {
  return request("/profiles", { method: "POST", body: JSON.stringify(body) });
}

export function updateProfile(profileId, body) {
  return request(`/profiles/${profileId}`, { method: "PATCH", body: JSON.stringify(body) });
}
