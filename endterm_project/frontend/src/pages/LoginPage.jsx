import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../auth-context.jsx";
import { useTitle } from "../hooks.js";
import { safeNext } from "../params.js";

export default function LoginPage() {
  const { user, ready, signIn } = useAuth();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const next = safeNext(params.get("next"));
  useTitle("Log in");

  if (ready && user) return <Navigate to={next} replace />;

  async function onSubmit(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      await signIn({ email, password });
      navigate(next);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  const signupTo = params.get("next") ? `/signup?next=${encodeURIComponent(params.get("next"))}` : "/signup";

  return (
    <section className="narrow">
      <p className="eyebrow">Welcome back</p>
      <h1 className="compact">Log in</h1>
      <p className="lede">Your habits, categories, and notes are on this account. The public board stays readable either way.</p>
      <form className="card" onSubmit={onSubmit}>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <label htmlFor="login-email">Email</label>
        <input
          id="login-email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <label htmlFor="login-password">Password</label>
        <input
          id="login-password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <button className="primary" type="submit" disabled={pending}>
          {pending ? "Signing in…" : "Log in"}
        </button>
      </form>
      <p className="hint">
        New here? <Link to={signupTo}>Create an account</Link>
      </p>
    </section>
  );
}
