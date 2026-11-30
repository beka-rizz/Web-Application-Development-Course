import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listCourses } from "../api.js";
import { useAuth } from "../auth.jsx";
import { formatError } from "../format.js";

export default function Catalog() {
  const { user, ready } = useAuth();
  const [courses, setCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    document.title = "Courses — Attendance";
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError("");
      try {
        const data = await listCourses();
        if (!cancelled) setCourses(data);
      } catch (err) {
        if (!cancelled) setError(formatError(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  return (
    <section className="page">
      <p className="eyebrow">Course catalog</p>
      <h1>What is being taught</h1>
      <p className="lede">
        Course titles are public. Sign in to see the students on a roll and mark who was present,
        absent, or late.
      </p>

      {loading ? (
        <p className="status" role="status">
          Loading courses…
        </p>
      ) : null}

      {error ? (
        <div className="stack">
          <p className="banner error" role="alert">
            {error}
          </p>
          <button type="button" className="button" onClick={() => setReloadKey((value) => value + 1)}>
            Try again
          </button>
        </div>
      ) : null}

      {!loading && !error && courses.length === 0 ? <p>No courses yet.</p> : null}

      <div className="cards">
        {!loading && !error
          ? courses.map((course) => (
              <article className="card" key={course.id}>
                <p className="code">{course.code}</p>
                <h2>{course.name}</h2>
                <p>{course.description || "No description."}</p>
                <p className="counts">
                  {course._count.students} students · {course._count.sessions} sessions
                </p>
                {ready ? (
                  user ? (
                    <Link className="text-link" to="/attendance" state={{ courseId: course.id }}>
                      Open roll
                    </Link>
                  ) : (
                    <Link
                      className="text-link"
                      to="/login"
                      state={{ from: "/attendance", courseId: course.id }}
                    >
                      Sign in to mark attendance
                    </Link>
                  )
                ) : null}
              </article>
            ))
          : null}
      </div>
    </section>
  );
}
