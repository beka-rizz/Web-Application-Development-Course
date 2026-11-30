import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth.jsx";

export default function Layout() {
  const { user, logout } = useAuth();

  return (
    <div className="shell">
      <header className="topbar">
        <div className="wrap bar">
          <NavLink to="/" className="brand" end>
            <span className="mark">At</span>
            <span>Attendance</span>
          </NavLink>
          <nav className="nav">
            <NavLink to="/" end>
              Courses
            </NavLink>
            <NavLink to="/attendance">Attendance</NavLink>
            <NavLink to="/profile">Profile</NavLink>
          </nav>
          <div className="account">
            {user ? (
              <>
                <span className="who">{user.profile?.fullName || user.username}</span>
                <button type="button" className="button ghost" onClick={logout}>
                  Log out
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login" className="button ghost">
                  Log in
                </NavLink>
                <NavLink to="/signup" className="button">
                  Create account
                </NavLink>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="wrap main">
        <Outlet />
      </main>
    </div>
  );
}
