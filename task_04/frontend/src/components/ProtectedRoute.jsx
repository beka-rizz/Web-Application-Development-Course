import { useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../auth.jsx";

export default function ProtectedRoute({ children }) {
  const { user, ready, authError, reload } = useAuth();
  const location = useLocation();
  const [retrying, setRetrying] = useState(false);

  if (!ready) {
    return (
      <p className="status" role="status">
        Checking your session…
      </p>
    );
  }

  if (authError && !user) {
    return (
      <section className="page narrow">
        <p className="banner error" role="alert">
          {authError}
        </p>
        <button
          type="button"
          className="button"
          disabled={retrying}
          onClick={async () => {
            setRetrying(true);
            try {
              await reload();
            } finally {
              setRetrying(false);
            }
          }}
        >
          {retrying ? "Trying…" : "Try again"}
        </button>
      </section>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return children;
}
