import { useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth-context.jsx";

export default function Layout() {
  const { user, ready, bootError, refresh, signOut } = useAuth();
  const [leaving, setLeaving] = useState(false);
  const [navError, setNavError] = useState("");

  async function onLogout() {
    setLeaving(true);
    setNavError("");
    try {
      await signOut();
    } catch (error) {
      setNavError(error.message);
    } finally {
      setLeaving(false);
    }
  }

  return (
    <div className="page">
      <header className="topbar">
        <Link className="brand" to="/">
          Streakline
        </Link>
        <nav className="nav" aria-label="Primary">
          <NavLink to="/explore">Explore</NavLink>
          {!ready ? <span className="hint inline">Checking session…</span> : null}
          {ready && user ? (
            <>
              <NavLink to="/habits">Habits</NavLink>
              <NavLink to="/categories">Categories</NavLink>
              <NavLink to="/account" className="who">
                {user.display_name}
              </NavLink>
              <button type="button" onClick={onLogout} disabled={leaving}>
                {leaving ? "Signing out…" : "Log out"}
              </button>
            </>
          ) : null}
          {ready && !user ? (
            <>
              <NavLink to="/login">Log in</NavLink>
              <NavLink to="/signup" className="nav-strong">
                Sign up
              </NavLink>
            </>
          ) : null}
        </nav>
      </header>
      {bootError ? (
        <div className="banner" role="alert">
          <p>{bootError}</p>
          <button type="button" onClick={() => refresh()}>
            Retry
          </button>
        </div>
      ) : null}
      {navError ? (
        <p className="error" role="alert">
          {navError}
        </p>
      ) : null}
      <Outlet />
      <footer>A current streak includes today or yesterday. Two missed days reset it to zero.</footer>
    </div>
  );
}
