import { useEffect, useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { formatError } from "../format.js";

function destination(state) {
  const from = state?.from;
  if (from && from !== "/login" && from !== "/signup") return from;
  return "/attendance";
}

export default function Signup() {
  const { user, signup } = useAuth();
  const location = useLocation();
  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    document.title = "Create account — Attendance";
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

  async function submit(event) {
    event.preventDefault();
    if (password !== confirm) {
      setError("New password and confirmation do not match.");
      return;
    }
    setPending(true);
    setError("");
    try {
      await signup({
        username,
        email,
        password,
        fullName: fullName.trim() || null,
      });
    } catch (err) {
      setError(formatError(err));
      setPending(false);
    }
  }

  return (
    <section className="page narrow">
      <p className="eyebrow">Create account</p>
      <h1>Join the board</h1>
      <p className="lede">
        An account is for the person taking attendance. Students on the roll do not log in here.
      </p>
      <form className="stack" onSubmit={submit}>
        {error ? (
          <p className="banner error" role="alert">
            {error}
          </p>
        ) : null}
        <label className="field">
          <span>Full name</span>
          <input
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            maxLength={80}
            placeholder="Optional"
          />
        </label>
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
            minLength={3}
            maxLength={30}
          />
          <small>3–30 characters. Letters, numbers, and underscores. Stored in lowercase.</small>
        </label>
        <label className="field">
          <span>Email</span>
          <input
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              setError("");
            }}
            required
          />
        </label>
        <label className="field">
          <span>Password</span>
          <input
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(event) => {
              setPassword(event.target.value);
              setError("");
            }}
            required
            minLength={8}
            maxLength={72}
          />
          <small>At least 8 characters.</small>
        </label>
        <label className="field">
          <span>Confirm password</span>
          <input
            type="password"
            autoComplete="new-password"
            value={confirm}
            onChange={(event) => {
              setConfirm(event.target.value);
              setError("");
            }}
            required
            minLength={8}
            maxLength={72}
          />
        </label>
        <button className="button" type="submit" disabled={pending}>
          {pending ? "Creating account…" : "Create account"}
        </button>
      </form>
      <p className="footnote">
        Already registered? <Link to="/login">Sign in</Link>
      </p>
    </section>
  );
}
