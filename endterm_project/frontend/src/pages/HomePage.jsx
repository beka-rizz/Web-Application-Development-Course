import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchPublicHabits, fetchSummary } from "../api/board.js";
import { createCheckin } from "../api/checkins.js";
import { fetchHabits } from "../api/habits.js";
import { useAuth } from "../auth-context.jsx";
import HabitCard from "../components/HabitCard.jsx";
import { greeting, localISODate, prettyDate } from "../dates.js";
import { useTitle } from "../hooks.js";

export default function HomePage() {
  const { user, ready } = useAuth();
  useTitle("");
  if (!ready) return <p className="hint">Loading…</p>;
  return user ? <MemberHome user={user} /> : <GuestHome />;
}

function GuestHome() {
  const [board, setBoard] = useState(null);
  const [error, setError] = useState("");
  const asOf = localISODate();

  useEffect(() => {
    let cancelled = false;
    fetchPublicHabits({ page_size: "3", as_of: asOf })
      .then((data) => {
        if (!cancelled) setBoard(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [asOf]);

  return (
    <section className="home">
      <p className="eyebrow">Habit tracker</p>
      <h1>Show up often enough to count.</h1>
      <p className="lede">
        Streakline keeps a private ledger of the days you keep a habit, then tells you the current
        streak and the longest one. Guests can read habits people choose to publish. The notes stay
        with the owner.
      </p>
      <div className="cta-row">
        <Link className="primary link-button" to="/signup">
          Create an account
        </Link>
        <Link className="ghost link-button" to="/explore">
          Browse the board
        </Link>
      </div>
      <div className="steps">
        <article className="step">
          <span>1</span>
          <h2>Name a small habit</h2>
          <p>Something you can finish on a bad day. Put it in a category if you want a shelf for it.</p>
        </article>
        <article className="step">
          <span>2</span>
          <h2>Log the day</h2>
          <p>One check-in per habit per date. Remove a day and the streak is counted again.</p>
        </article>
        <article className="step">
          <span>3</span>
          <h2>Publish the streak</h2>
          <p>A public habit appears on the board with its dates. The note you wrote does not.</p>
        </article>
      </div>
      <section>
        <div className="section-head">
          <h2>On the board</h2>
          <Link to="/explore">See all</Link>
        </div>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        {!board ? <p className="hint">Loading public habits…</p> : null}
        {board && board.habits.length === 0 ? (
          <p className="empty">The board is quiet. The first published habit will show up here.</p>
        ) : null}
        <div className="public-grid">
          {(board?.habits || []).map((habit) => (
            <PublicTeaser key={habit.id} habit={habit} />
          ))}
        </div>
      </section>
    </section>
  );
}

function MemberHome({ user }) {
  const asOf = localISODate();
  const [summary, setSummary] = useState(null);
  const [open, setOpen] = useState(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(0);

  async function load(isCurrent = () => true) {
    const [nextSummary, nextOpen] = await Promise.all([
      fetchSummary(asOf),
      fetchHabits({ checked: "no", page: "1", page_size: "4", as_of: asOf }),
    ]);
    if (!isCurrent()) return;
    setSummary(nextSummary);
    setOpen(nextOpen);
  }

  useEffect(() => {
    let cancelled = false;
    load(() => !cancelled).catch((err) => {
      if (!cancelled) setError(err.message);
    });
    return () => {
      cancelled = true;
    };
  }, [asOf]);

  async function logToday(habit) {
    setPending(habit.id);
    setError("");
    try {
      await createCheckin(habit.id, { checked_on: asOf });
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(0);
    }
  }

  return (
    <section className="home">
      <p className="eyebrow">Your desk</p>
      <h1>{greeting(user.display_name)}</h1>
      <p className="lede">
        {prettyDate(asOf)} — habits you have not logged today are listed below. Publishing one puts the
        streak on the board and leaves the note on this account.
      </p>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
      {summary ? (
        <div className="stats">
          <p className="stat current">
            <strong>{summary.still_open}</strong>
            <span>Still open</span>
          </p>
          <p className="stat">
            <strong>{summary.logged_today}</strong>
            <span>Logged today</span>
          </p>
          <p className="stat">
            <strong>{summary.active_streaks}</strong>
            <span>Active streaks</span>
          </p>
          <p className="stat">
            <strong>{summary.best_longest_streak}</strong>
            <span>Best streak</span>
          </p>
        </div>
      ) : (
        <p className="hint">Loading your counts…</p>
      )}
      {summary ? (
        <p className="hint">
          {summary.habit_count} {summary.habit_count === 1 ? "habit" : "habits"}
          {summary.public_count ? ` · ${summary.public_count} on the public board` : ""}.
        </p>
      ) : null}
      <div className="section-head">
        <h2>Still open today</h2>
        <Link to={`/habits?checked=no&as_of=${asOf}`}>All habits</Link>
      </div>
      {open && open.habits.length === 0 ? (
        <p className="empty">
          {summary && summary.habit_count === 0
            ? "You have no habits yet."
            : "You are caught up for today."}{" "}
          <Link to="/habits">Add or review habits</Link>
        </p>
      ) : null}
      <div className="habit-list">
        {(open?.habits || []).map((habit) => (
          <HabitCard
            key={habit.id}
            habit={habit}
            to={`/habits/${habit.id}?as_of=${asOf}`}
            logging={pending === habit.id}
            onLogToday={() => logToday(habit)}
          />
        ))}
      </div>
    </section>
  );
}

function PublicTeaser({ habit }) {
  return (
    <Link className="public-card" to={`/explore/${habit.id}`}>
      <span className="habit-meta">{habit.owner.display_name}</span>
      <strong>{habit.name}</strong>
      <span className="streak-num">{habit.current_streak}</span>
      <span className="habit-meta">current streak · longest {habit.longest_streak}</span>
    </Link>
  );
}
