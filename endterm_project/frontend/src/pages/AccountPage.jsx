import { useEffect, useState } from "react";
import { fetchCurrentUser, updateAccount } from "../api/auth.js";
import { useAuth } from "../auth-context.jsx";
import { useTitle } from "../hooks.js";

export default function AccountPage() {
  const { user, refresh } = useAuth();
  const [profile, setProfile] = useState(user);
  const [name, setName] = useState(user?.display_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [emailPassword, setEmailPassword] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState("");
  useTitle("Account");

  useEffect(() => {
    let cancelled = false;
    fetchCurrentUser()
      .then((next) => {
        if (cancelled) return;
        setProfile(next);
        setName(next.display_name);
        setEmail(next.email);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function save(body, key) {
    setPending(key);
    setError("");
    setMessage("");
    try {
      const next = await updateAccount(body);
      setProfile(next);
      setName(next.display_name);
      setEmail(next.email);
      setMessage("Saved.");
      await refresh();
      if (key === "password") {
        setCurrentPassword("");
        setPassword("");
        setConfirm("");
      }
      if (key === "email") setEmailPassword("");
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  return (
    <section className="stack narrow">
      <div>
        <p className="eyebrow">Account</p>
        <h1 className="compact">{profile?.display_name || "Account"}</h1>
        <p className="lede">This name is what the public board shows when you publish a habit. Your email stays private.</p>
      </div>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
      {message ? <p className="success">{message}</p> : null}
      <form
        className="card"
        onSubmit={(event) => {
          event.preventDefault();
          save({ display_name: name }, "name");
        }}
      >
        <h2>Name</h2>
        <label htmlFor="account-name">Display name</label>
        <input id="account-name" value={name} maxLength={60} required onChange={(event) => setName(event.target.value)} />
        <button className="primary" type="submit" disabled={pending === "name"}>
          {pending === "name" ? "Saving…" : "Save name"}
        </button>
      </form>
      <form
        className="card"
        onSubmit={(event) => {
          event.preventDefault();
          save({ email, current_password: emailPassword }, "email");
        }}
      >
        <h2>Email</h2>
        <label htmlFor="account-email">Email</label>
        <input
          id="account-email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <label htmlFor="account-email-password">Current password</label>
        <input
          id="account-email-password"
          type="password"
          autoComplete="current-password"
          required
          value={emailPassword}
          onChange={(event) => setEmailPassword(event.target.value)}
        />
        <button className="primary" type="submit" disabled={pending === "email"}>
          {pending === "email" ? "Saving…" : "Save email"}
        </button>
      </form>
      <form
        className="card"
        onSubmit={(event) => {
          event.preventDefault();
          if (password !== confirm) {
            setError("Those passwords do not match.");
            setMessage("");
            return;
          }
          save({ current_password: currentPassword, password }, "password");
        }}
      >
        <h2>Password</h2>
        <label htmlFor="account-current">Current password</label>
        <input
          id="account-current"
          type="password"
          autoComplete="current-password"
          required
          value={currentPassword}
          onChange={(event) => setCurrentPassword(event.target.value)}
        />
        <label htmlFor="account-next">New password</label>
        <input
          id="account-next"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          maxLength={72}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <label htmlFor="account-confirm">Confirm new password</label>
        <input
          id="account-confirm"
          type="password"
          autoComplete="new-password"
          required
          value={confirm}
          onChange={(event) => setConfirm(event.target.value)}
        />
        <button className="primary" type="submit" disabled={pending === "password"}>
          {pending === "password" ? "Saving…" : "Change password"}
        </button>
      </form>
    </section>
  );
}
