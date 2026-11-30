import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import {
  createAttendance,
  createSession,
  deleteAttendance,
  deleteSession,
  listCourseSessions,
  listCourseStudents,
  listCourses,
  listSessionAttendances,
  updateAttendance,
} from "../api.js";
import { formatError, formatWhen } from "../format.js";

const STATUS_LABEL = {
  PRESENT: "Present",
  ABSENT: "Absent",
  LATE: "Late",
};

function buildDrafts(studentRows, attendanceRows) {
  const byStudent = new Map(attendanceRows.map((row) => [row.studentId, row]));
  const drafts = {};
  for (const student of studentRows) {
    const record = byStudent.get(student.id);
    drafts[student.id] = {
      status: record ? record.status : "",
      note: record?.note || "",
      message: "",
      error: "",
    };
  }
  return drafts;
}

export default function Attendance() {
  const location = useLocation();
  const preferredCourse = useRef(location.state?.courseId ?? null);
  const studentsRef = useRef([]);
  const generation = useRef(0);
  const courseIdRef = useRef(null);
  const sessionIdRef = useRef(null);

  const [courses, setCourses] = useState([]);
  const [courseId, setCourseId] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [students, setStudents] = useState([]);
  const [records, setRecords] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [loadingRoll, setLoadingRoll] = useState(false);
  const [loadingRecords, setLoadingRecords] = useState(false);
  const [pageError, setPageError] = useState("");
  const [rollError, setRollError] = useState("");
  const [formError, setFormError] = useState("");
  const [pendingId, setPendingId] = useState(null);
  const [pendingForm, setPendingForm] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [topic, setTopic] = useState("");
  const [when, setWhen] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  studentsRef.current = students;
  courseIdRef.current = courseId;
  sessionIdRef.current = sessionId;
  const selected = sessions.find((session) => session.id === sessionId) || null;

  useEffect(() => {
    document.title = "Roll — Attendance";
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoadingCourses(true);
      setPageError("");
      try {
        const data = await listCourses();
        if (cancelled) return;
        setCourses(data);
        setCourseId((current) => {
          if (current && data.some((course) => course.id === current)) return current;
          return (
            data.find((course) => course.id === preferredCourse.current)?.id ?? data[0]?.id ?? null
          );
        });
      } catch (error) {
        if (!cancelled) setPageError(formatError(error));
      } finally {
        if (!cancelled) setLoadingCourses(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  useEffect(() => {
    if (!courseId) return undefined;
    const token = ++generation.current;
    setLoadingRoll(true);
    setRollError("");
    setFormError("");
    setConfirmDelete(false);
    setRecords([]);
    setDrafts({});
    setStudents([]);
    setSessions([]);
    (async () => {
      try {
        const [studentRows, sessionRows] = await Promise.all([
          listCourseStudents(courseId),
          listCourseSessions(courseId),
        ]);
        if (token !== generation.current) return;
        setStudents(studentRows);
        setSessions(sessionRows);
        setLoadingRecords(Boolean(sessionRows[0]));
        setSessionId(sessionRows[0]?.id ?? null);
      } catch (error) {
        if (token === generation.current) setRollError(formatError(error));
      } finally {
        if (token === generation.current) setLoadingRoll(false);
      }
    })();
    return () => {
      generation.current += 1;
    };
  }, [courseId]);

  useEffect(() => {
    if (!sessionId) {
      setRecords([]);
      setDrafts({});
      setLoadingRecords(false);
      return undefined;
    }
    const token = ++generation.current;
    setLoadingRecords(true);
    setRollError("");
    (async () => {
      try {
        const rows = await listSessionAttendances(sessionId);
        if (token !== generation.current) return;
        setRecords(rows);
        setDrafts(buildDrafts(studentsRef.current, rows));
      } catch (error) {
        if (token === generation.current) setRollError(formatError(error));
      } finally {
        if (token === generation.current) setLoadingRecords(false);
      }
    })();
    return () => {
      generation.current += 1;
    };
  }, [sessionId]);

  function rememberCount(nextRecords) {
    setSessions((current) =>
      current.map((session) =>
        session.id === sessionId
          ? { ...session, _count: { attendances: nextRecords.length } }
          : session,
      ),
    );
  }

  function editDraft(studentId, patch) {
    setDrafts((current) => ({
      ...current,
      [studentId]: {
        ...(current[studentId] || { status: "", note: "", message: "", error: "" }),
        ...patch,
        message: "",
        error: "",
      },
    }));
  }

  async function saveRow(student) {
    const draft = drafts[student.id] || { status: "", note: "" };
    if (!draft.status) {
      editDraft(student.id, {});
      setDrafts((current) => ({
        ...current,
        [student.id]: {
          ...(current[student.id] || { status: "", note: "" }),
          error: "Choose a status first.",
          message: "",
        },
      }));
      return;
    }
    const record = records.find((item) => item.studentId === student.id);
    const activeSession = sessionId;
    setPendingId(student.id);
    try {
      const payload = { status: draft.status, note: draft.note.trim() || null };
      const saved = record
        ? await updateAttendance(record.id, payload)
        : await createAttendance({ ...payload, studentId: student.id, sessionId: activeSession });
      if (sessionIdRef.current !== activeSession) return;
      const nextRecords = record
        ? records.map((item) => (item.id === record.id ? saved : item))
        : [...records, saved];
      setRecords(nextRecords);
      rememberCount(nextRecords);
      setDrafts((current) => ({
        ...current,
        [student.id]: { ...current[student.id], status: saved.status, note: saved.note || "", message: "Saved", error: "" },
      }));
    } catch (error) {
      setDrafts((current) => ({
        ...current,
        [student.id]: { ...(current[student.id] || draft), message: "", error: formatError(error) },
      }));
    } finally {
      setPendingId(null);
    }
  }

  async function removeRow(student) {
    const record = records.find((item) => item.studentId === student.id);
    if (!record) return;
    const activeSession = sessionId;
    setPendingId(student.id);
    try {
      await deleteAttendance(record.id);
      if (sessionIdRef.current !== activeSession) return;
      const nextRecords = records.filter((item) => item.id !== record.id);
      setRecords(nextRecords);
      rememberCount(nextRecords);
      setDrafts((current) => ({
        ...current,
        [student.id]: { status: "", note: "", message: "Removed", error: "" },
      }));
    } catch (error) {
      setDrafts((current) => ({
        ...current,
        [student.id]: { ...(current[student.id] || {}), message: "", error: formatError(error) },
      }));
    } finally {
      setPendingId(null);
    }
  }

  async function addSession(event) {
    event.preventDefault();
    const parsed = new Date(when);
    if (Number.isNaN(parsed.getTime())) {
      setFormError("Enter a valid date and time.");
      return;
    }
    const activeCourse = courseId;
    setPendingForm(true);
    setFormError("");
    try {
      const created = await createSession({
        topic: topic.trim(),
        date: parsed.toISOString(),
        courseId: activeCourse,
      });
      if (courseIdRef.current !== activeCourse) return;
      const sessionRows = await listCourseSessions(activeCourse);
      if (courseIdRef.current !== activeCourse) return;
      setTopic("");
      setWhen("");
      setSessions(sessionRows);
      setSessionId(created.id);
    } catch (error) {
      setFormError(formatError(error));
    } finally {
      setPendingForm(false);
    }
  }

  async function removeSession() {
    const activeCourse = courseId;
    const activeSession = sessionId;
    setPendingForm(true);
    setFormError("");
    try {
      await deleteSession(activeSession);
      if (courseIdRef.current !== activeCourse) return;
      const sessionRows = await listCourseSessions(activeCourse);
      if (courseIdRef.current !== activeCourse) return;
      setConfirmDelete(false);
      setSessions(sessionRows);
      setSessionId(sessionRows[0]?.id ?? null);
    } catch (error) {
      setFormError(formatError(error));
    } finally {
      setPendingForm(false);
    }
  }

  const busy = loadingRoll || loadingRecords;

  return (
    <section className="page">
      <p className="eyebrow">Roll</p>
      <h1>Mark attendance</h1>
      <p className="lede">
        Pick a course and a session, then save a status for each student. Writes go out with your
        token. A missing or expired token sends you back to sign in.
      </p>

      {loadingCourses ? (
        <p className="status" role="status">
          Loading courses…
        </p>
      ) : null}
      {pageError ? (
        <div className="stack">
          <p className="banner error" role="alert">
            {pageError}
          </p>
          <button type="button" className="button" onClick={() => setReloadKey((value) => value + 1)}>
            Try again
          </button>
        </div>
      ) : null}

      {!loadingCourses && !pageError && courses.length > 0 ? (
        <label className="field course-pick">
          <span>Course</span>
          <select
            value={courseId || ""}
            onChange={(event) => setCourseId(Number(event.target.value))}
          >
            {courses.map((course) => (
              <option key={course.id} value={course.id}>
                {course.code} — {course.name}
              </option>
            ))}
          </select>
        </label>
      ) : null}

      {!loadingCourses && !pageError && courses.length === 0 ? <p>No courses yet.</p> : null}

      {courseId ? (
        <div className="roll">
          <aside className="card sessions">
            <h2>Sessions</h2>
            {loadingRoll ? (
              <p className="status" role="status">
                Loading sessions…
              </p>
            ) : null}
            {!loadingRoll && sessions.length === 0 ? <p>No sessions yet.</p> : null}
            <div className="session-list">
              {sessions.map((session) => (
                <button
                  key={session.id}
                  type="button"
                  className={session.id === sessionId ? "session active" : "session"}
                  aria-current={session.id === sessionId ? "true" : undefined}
                  onClick={() => {
                    setConfirmDelete(false);
                    setSessionId(session.id);
                  }}
                >
                  <strong>{session.topic}</strong>
                  <span>{formatWhen(session.date)}</span>
                  <span>{session._count?.attendances ?? 0} marked</span>
                </button>
              ))}
            </div>
            <form className="stack" onSubmit={addSession}>
              <h3>Add a session</h3>
              {formError ? (
                <p className="banner error" role="alert">
                  {formError}
                </p>
              ) : null}
              <label className="field">
                <span>Topic</span>
                <input
                  value={topic}
                  onChange={(event) => setTopic(event.target.value)}
                  required
                  maxLength={200}
                />
              </label>
              <label className="field">
                <span>Date and time</span>
                <input
                  type="datetime-local"
                  value={when}
                  onChange={(event) => setWhen(event.target.value)}
                  required
                />
              </label>
              <button className="button" type="submit" disabled={pendingForm || !courseId}>
                {pendingForm ? "Saving…" : "Add session"}
              </button>
            </form>
          </aside>

          <div className="card sheet">
            {selected ? (
              <div className="sheet-head">
                <div>
                  <h2>{selected.topic}</h2>
                  <p className="hint">{formatWhen(selected.date)}</p>
                </div>
                {confirmDelete ? (
                  <div className="row">
                    <button
                      type="button"
                      className="button danger"
                      disabled={pendingForm}
                      onClick={removeSession}
                    >
                      {pendingForm ? "Deleting…" : "Confirm delete"}
                    </button>
                    <button
                      type="button"
                      className="button secondary"
                      onClick={() => setConfirmDelete(false)}
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button type="button" className="button danger" onClick={() => setConfirmDelete(true)}>
                    Delete session
                  </button>
                )}
              </div>
            ) : (
              <h2>No session selected</h2>
            )}

            {rollError ? (
              <p className="banner error" role="alert">
                {rollError}
              </p>
            ) : null}
            {busy ? (
              <p className="status" role="status">
                Loading the roll…
              </p>
            ) : null}
            {!busy && selected && students.length === 0 ? (
              <p>No students are enrolled in this course.</p>
            ) : null}
            {!busy && !selected && !loadingRoll ? <p>Add a session to start a roll.</p> : null}

            {!busy && selected && students.length > 0 ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Student</th>
                      <th>Status</th>
                      <th>Note</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {students.map((student) => {
                      const draft = drafts[student.id] || { status: "", note: "", message: "", error: "" };
                      const record = records.find((item) => item.studentId === student.id);
                      const pending = pendingId !== null;
                      return (
                        <tr key={student.id}>
                          <td>
                            <strong>
                              {student.firstName} {student.lastName}
                            </strong>
                            <span className="muted block">{student.studentNumber}</span>
                          </td>
                          <td>
                            <select
                              aria-label={`Status for ${student.firstName} ${student.lastName}`}
                              value={draft.status}
                              disabled={pending}
                              onChange={(event) => editDraft(student.id, { status: event.target.value })}
                            >
                              <option value="">Not marked</option>
                              <option value="PRESENT">Present</option>
                              <option value="ABSENT">Absent</option>
                              <option value="LATE">Late</option>
                            </select>
                            {draft.status ? (
                              <span className={`badge ${draft.status.toLowerCase()}`}>
                                {STATUS_LABEL[draft.status]}
                              </span>
                            ) : null}
                          </td>
                          <td>
                            <input
                              className="note-input"
                              aria-label={`Note for ${student.firstName} ${student.lastName}`}
                              value={draft.note}
                              maxLength={300}
                              disabled={pending}
                              onChange={(event) => editDraft(student.id, { note: event.target.value })}
                            />
                          </td>
                          <td className="actions">
                            <button
                              type="button"
                              className="button"
                              disabled={pending || !draft.status}
                              onClick={() => saveRow(student)}
                            >
                              {pendingId === student.id ? "Saving…" : record ? "Update" : "Mark"}
                            </button>
                            {record ? (
                              <button
                                type="button"
                                className="button secondary"
                                disabled={pending}
                                onClick={() => removeRow(student)}
                              >
                                Remove
                              </button>
                            ) : null}
                            {draft.message ? <span className="ok-text">{draft.message}</span> : null}
                            {draft.error ? <span className="error-text">{draft.error}</span> : null}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </section>
  );
}
