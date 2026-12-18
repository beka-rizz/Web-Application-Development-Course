import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../auth-context.jsx";
import { useTitle } from "../hooks.js";
import { safeNext } from "../params.js";

export default function SignupPage() {
  const { user, ready, signUp } = useAuth();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const next = safeNext(params.get("next"));
  useTitle("Sign up");

  if (ready && user) return <Navigate to={next} replace />;

  async function onSubmit(event) {
    event.preventDefault();
    if (password !== confirm) {
      setError("Those passwords do not match.");
      return;
    }
    setPending(true);
    setError("");
    try {
      await signUp({ email, password, display_name: displayName });
      navigate(next);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  const loginTo = params.get("next") ? `/login?next=${encodeURIComponent(params.get("next"))}` : "/login";

  return (
    <section className="narrow">
      <p className="eyebrow">New ledger</p>
      <h1 className="compact">Create an account</h1>
      <p className="lede">There is no shared demo login. This account is the only place your habits are stored.</p>
      <form className="card" onSubmit={onSubmit}>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <label htmlFor="signup-name">Name</label>
        <input
          id="signup-name"
          autoComplete="nickname"
          required
          maxLength={60}
          value={displayName}
          onChange={(event) => setDisplayName(event.target.value)}
        />
        <label htmlFor="signup-email">Email</label>
        <input
          id="signup-email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <label htmlFor="signup-password">Password</label>
        <input
          id="signup-password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          maxLength={72}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <p className="hint">8 to 72 characters.</p>
        <label htmlFor="signup-confirm">Confirm password</label>
        <input
          id="signup-confirm"
          type="password"
          autoComplete="new-password"
          required
          value={confirm}
          onChange={(event) => setConfirm(event.target.value)}
        />
        <button className="primary" type="submit" disabled={pending}>
          {pending ? "Creating…" : "Create account"}
        </button>
      </form>
      <p className="hint">
        Already tracking? <Link to={loginTo}>Log in</Link>
      </p>
    </section>
  );
}
