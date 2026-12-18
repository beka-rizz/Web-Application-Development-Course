import { Link } from "react-router-dom";

export default function HabitCard({ habit, to, onLogToday, logging }) {
  return (
    <article className="habit">
      <Link to={to} className="habit-open">
        <span>
          <span className="habit-name">{habit.name}</span>
          <span className="pills">
            {habit.category ? <span className="pill">{habit.category.name}</span> : null}
            <span className={habit.visibility === "public" ? "pill live" : "pill"}>
              {habit.visibility === "public" ? "Public" : "Private"}
            </span>
          </span>
          <span className="habit-meta">
            Longest {habit.longest_streak} · {habit.total_checkins} check-ins
          </span>
        </span>
        <span className="habit-count">
          <strong>{habit.current_streak}</strong>
          <span>current</span>
        </span>
      </Link>
      {onLogToday ? (
        <button type="button" className="tiny" disabled={habit.checked_in_on || logging} onClick={onLogToday}>
          {habit.checked_in_on ? "Logged today" : logging ? "Saving…" : "Log today"}
        </button>
      ) : null}
    </article>
  );
}
