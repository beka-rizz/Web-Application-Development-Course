import { buildDays, prettyDate } from "../dates.js";

export default function StreakPanel({ stats, asOf, onPickDate }) {
  if (!stats) return <p className="hint">Counting streaks…</p>;
  const longest = stats.longest_streak || 1;
  return (
    <>
      <div className="stats">
        <p className="stat current">
          <strong>{stats.current_streak}</strong>
          <span>Current streak</span>
        </p>
        <p className="stat">
          <strong>{stats.longest_streak}</strong>
          <span>Longest streak</span>
        </p>
        <p className="stat">
          <strong>{stats.total_checkins}</strong>
          <span>Check-ins</span>
        </p>
      </div>
      <p className="hint rule">
        Current stays alive through today and yesterday. Two missed days reset it to zero. Longest is
        the best run in the whole history.
      </p>
      <h3>Last 21 days</h3>
      <div className="days">
        {buildDays(asOf, stats.checkins).map((day) => {
          const className = day.checked ? "day on" : "day";
          if (!onPickDate) {
            return (
              <div key={day.key} className={className} data-today={day.today ? "true" : "false"} title={prettyDate(day.key)}>
                <span>{day.weekday}</span>
                {day.day}
              </div>
            );
          }
          return (
            <button
              key={day.key}
              type="button"
              className={className}
              data-today={day.today ? "true" : "false"}
              title={`${prettyDate(day.key)}${day.checked ? " · logged" : ""}`}
              onClick={() => onPickDate(day.key)}
            >
              <span>{day.weekday}</span>
              {day.day}
            </button>
          );
        })}
      </div>
      <h3>Streaks</h3>
      {stats.streaks.length === 0 ? (
        <p className="hint">No check-ins yet.</p>
      ) : (
        <ul className="runs">
          {stats.streaks.map((streak) => (
            <li key={`${streak.start_date}-${streak.end_date}`}>
              <div className="bar">
                <span
                  className={streak.active ? "live" : ""}
                  style={{ width: `${Math.max(8, (streak.length / longest) * 100)}%` }}
                />
              </div>
              <p>
                <strong>
                  {streak.length} {streak.length === 1 ? "day" : "days"}
                </strong>
                <span>
                  {streak.start_date === streak.end_date
                    ? prettyDate(streak.start_date)
                    : `${prettyDate(streak.start_date)} – ${prettyDate(streak.end_date)}`}
                </span>
                {streak.active ? <em>current</em> : null}
              </p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
