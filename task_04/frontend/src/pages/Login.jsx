import { useEffect, useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { formatError } from "../format.js";

function destination(state) {
  const from = state?.from;
  if (from && from !== "/login" && from !== "/signup") return from;
  return "/attendance";
}

export default function Login() {
  const { user, login } = useAuth();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    document.title = "Sign in — Attendance";
  }, []);

  if (user) {
    return (
      <Navigate
        to={destination(location.state)}
        replace
        state={{ courseId: location.state?.courseId }}
      />
    );
  }

  async function submit(event, nextUsername = username, nextPassword = password) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      await login(nextUsername, nextPassword);
    } catch (err) {
      setError(formatError(err));
      setPending(false);
    }
  }

  return (
    <section className="page narrow">
      <p className="eyebrow">Sign in</p>
      <h1>Open the roll</h1>
      <p className="lede">
        Seeded instructor account: <strong>demo</strong> / <strong>demo12345</strong>
      </p>
      <form className="stack" onSubmit={submit}>
        {error ? (
          <p className="banner error" role="alert">
            {error}
          </p>
        ) : null}
        <label className="field">
          <span>Username</span>
          <input
            autoComplete="username"
            value={username}
            onChange={(event) => {
              setUsername(event.target.value);
              setError("");
            }}
            required
          />
        </label>
        <label className="field">
          <span>Password</span>
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => {
              setPassword(event.target.value);
              setError("");
            }}
            required
          />
        </label>
        <div className="row">
          <button className="button" type="submit" disabled={pending}>
            {pending ? "Signing in…" : "Sign in"}
          </button>
          <button
            className="button secondary"
            type="button"
            disabled={pending}
            onClick={(event) => submit(event, "demo", "demo12345")}
          >
            Sign in as demo
          </button>
        </div>
      </form>
      <p className="footnote">
        No account yet? <Link to="/signup">Create one</Link>
      </p>
    </section>
  );
}
