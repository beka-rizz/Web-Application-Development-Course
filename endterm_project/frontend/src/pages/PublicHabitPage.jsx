import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchPublicHabit } from "../api/board.js";
import { useAuth } from "../auth-context.jsx";
import StreakPanel from "../components/StreakPanel.jsx";
import { useAsOf, useTitle } from "../hooks.js";

export default function PublicHabitPage() {
  const { habitId } = useParams();
  const { user } = useAuth();
  const [, , asOf] = useAsOf();
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  useTitle(stats?.habit?.name || "Published habit");

  useEffect(() => {
    if (!asOf) return undefined;
    let cancelled = false;
    setStats(null);
    setError("");
    fetchPublicHabit(habitId, asOf)
      .then((data) => {
        if (!cancelled) setStats(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [habitId, asOf]);

  return (
    <article className="card detail">
      <p className="eyebrow">Published habit</p>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
      {!stats && !error ? <p className="hint">Loading…</p> : null}
      {stats ? (
        <>
          <header className="detail-head">
            <div>
              <h1 className="compact">{stats.habit.name}</h1>
              <p className="hint">
                Kept by {stats.owner.display_name}. Check-in notes are not shown here.
              </p>
              {stats.habit.description ? <p>{stats.habit.description}</p> : null}
            </div>
            {stats.owned ? (
              <Link className="ghost link-button" to={`/habits/${habitId}?as_of=${asOf}`}>
                Edit this habit
              </Link>
            ) : user ? (
              <Link className="ghost link-button" to="/habits">
                Your habits
              </Link>
            ) : (
              <Link className="ghost link-button" to="/signup">
                Track your own
              </Link>
            )}
          </header>
          <StreakPanel stats={stats} asOf={asOf} />
        </>
      ) : null}
    </article>
  );
}
