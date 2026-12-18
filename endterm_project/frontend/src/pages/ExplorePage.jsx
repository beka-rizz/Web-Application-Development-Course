import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchPublicHabits } from "../api/board.js";
import { useAuth } from "../auth-context.jsx";
import Pagination from "../components/Pagination.jsx";
import { useAsOf, useTitle } from "../hooks.js";
import { setQuery } from "../params.js";

const SORTS = [
  ["current_streak:desc", "Current streak"],
  ["longest_streak:desc", "Longest streak"],
  ["total_checkins:desc", "Check-ins"],
  ["name:asc", "Name"],
  ["created_at:desc", "Newest"],
];

export default function ExplorePage() {
  const { user } = useAuth();
  const [params, setParams, asOf] = useAsOf();
  const [draft, setDraft] = useState(params.get("q") || "");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useTitle("Explore");

  useEffect(() => {
    setDraft(params.get("q") || "");
  }, [params]);

  useEffect(() => {
    if (!asOf) return undefined;
    let cancelled = false;
    setLoading(true);
    fetchPublicHabits(params)
      .then((next) => {
        if (!cancelled) {
          setData(next);
          setError("");
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [params, asOf]);

  const sortValue = `${params.get("sort") || "current_streak"}:${params.get("order") || "desc"}`;

  return (
    <section>
      <p className="eyebrow">Public board</p>
      <h1 className="compact">Habits in the open</h1>
      <p className="lede">
        {user
          ? "These streaks were published by their owners. Notes are not on this board. Open one of yours from Habits to edit it."
          : "You can read published streaks without an account. Sign up when you want a ledger of your own."}
      </p>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
      <form
        className="search-line"
        onSubmit={(event) => {
          event.preventDefault();
          setQuery(params, setParams, { q: draft.trim() }, true);
        }}
      >
        <label>
          Search
          <input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Name, intention, or person" />
        </label>
        <button className="primary" type="submit">
          Search
        </button>
      </form>
      <div className="filters">
        <label>
          Sort
          <select
            value={SORTS.some(([id]) => id === sortValue) ? sortValue : "current_streak:desc"}
            onChange={(event) => {
              const [sort, order] = event.target.value.split(":");
              setQuery(params, setParams, { sort, order }, true);
            }}
          >
            {SORTS.map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          className="ghost"
          onClick={() => {
            const next = new URLSearchParams();
            if (asOf) next.set("as_of", asOf);
            setParams(next);
          }}
        >
          Clear
        </button>
      </div>
      {loading ? <p className="hint">Loading the board…</p> : null}
      {data ? (
        <p className="hint">
          {data.total} published {data.total === 1 ? "habit" : "habits"}
        </p>
      ) : null}
      {data && data.habits.length === 0 ? <p className="empty">Nothing matches this search.</p> : null}
      <div className="public-grid">
        {(data?.habits || []).map((habit) => (
          <Link key={habit.id} className="public-card" to={`/explore/${habit.id}?as_of=${asOf}`}>
            <span className="pills">
              <span className="pill">{habit.owner.display_name}</span>
              {habit.owned ? <span className="pill live">Yours</span> : null}
            </span>
            <strong>{habit.name}</strong>
            {habit.description ? <span className="hint clamp">{habit.description}</span> : null}
            <span className="streak-num">{habit.current_streak}</span>
            <span className="habit-meta">
              current · longest {habit.longest_streak} · {habit.total_checkins} days
            </span>
          </Link>
        ))}
      </div>
      {data ? (
        <Pagination
          page={data.page}
          pages={data.pages}
          onPage={(page) => setQuery(params, setParams, { page: page === 1 ? "" : String(page) })}
        />
      ) : null}
    </section>
  );
}
