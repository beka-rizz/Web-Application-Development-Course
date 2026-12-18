import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchCategories } from "../api/categories.js";
import { createCheckin } from "../api/checkins.js";
import { createHabit, fetchHabits } from "../api/habits.js";
import HabitCard from "../components/HabitCard.jsx";
import Pagination from "../components/Pagination.jsx";
import { useAsOf, useTitle } from "../hooks.js";
import { setQuery } from "../params.js";
import { SUGGESTIONS } from "../suggestions.js";

const SORTS = [
  ["created_at:desc", "Newest"],
  ["name:asc", "Name"],
  ["current_streak:desc", "Current streak"],
  ["longest_streak:desc", "Longest streak"],
  ["total_checkins:desc", "Check-ins"],
];

export default function HabitsPage() {
  const navigate = useNavigate();
  const [params, setParams, asOf] = useAsOf();
  const [data, setData] = useState(null);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [visibility, setVisibility] = useState("private");
  const [categoryId, setCategoryId] = useState("");
  const [draft, setDraft] = useState(params.get("q") || "");
  useTitle("Habits");

  useEffect(() => {
    setDraft(params.get("q") || "");
  }, [params]);

  useEffect(() => {
    let cancelled = false;
    fetchCategories({ page: "1", page_size: "50", sort: "name", order: "asc" })
      .then((next) => {
        if (!cancelled) setCategories(next.categories);
      })
      .catch(() => {
        if (!cancelled) setCategories([]);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!asOf) return undefined;
    let cancelled = false;
    setLoading(true);
    fetchHabits(params)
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

  async function reload(preferred) {
    const next = await fetchHabits(params);
    setData(next);
    return preferred;
  }

  async function onCreate(event) {
    event.preventDefault();
    setFormError("");
    setPending("create");
    try {
      const habit = await createHabit(
        {
          name,
          description: description || null,
          visibility,
          category_id: categoryId ? Number(categoryId) : null,
        },
        asOf,
      );
      navigate(`/habits/${habit.id}?as_of=${asOf}`);
    } catch (err) {
      setFormError(err.message);
    } finally {
      setPending("");
    }
  }

  async function logToday(habit) {
    setPending(`today-${habit.id}`);
    setError("");
    try {
      await createCheckin(habit.id, { checked_on: asOf });
      await reload();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  const sortValue = `${params.get("sort") || "created_at"}:${params.get("order") || "desc"}`;

  return (
    <main className="layout">
      <section className="card composer">
        <h1 className="compact">New habit</h1>
        <p className="hint">Keep the name small enough to finish on a bad day.</p>
        <div className="chips">
          {SUGGESTIONS.map((item) => (
            <button
              key={item.name}
              type="button"
              className="chip"
              onClick={() => {
                setName(item.name);
                setDescription(item.description);
              }}
            >
              {item.name}
            </button>
          ))}
        </div>
        <form onSubmit={onCreate}>
          {formError ? (
            <p className="error" role="alert">
              {formError}
            </p>
          ) : null}
          <label htmlFor="habit-name">Name</label>
          <input id="habit-name" value={name} maxLength={120} required onChange={(event) => setName(event.target.value)} />
          <label htmlFor="habit-description">Intention</label>
          <textarea
            id="habit-description"
            value={description}
            maxLength={500}
            placeholder="Optional. What does done look like?"
            onChange={(event) => setDescription(event.target.value)}
          />
          <label htmlFor="habit-category">Category</label>
          <select id="habit-category" value={categoryId} onChange={(event) => setCategoryId(event.target.value)}>
            <option value="">No category</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
          <label htmlFor="habit-visibility">Visibility</label>
          <select id="habit-visibility" value={visibility} onChange={(event) => setVisibility(event.target.value)}>
            <option value="private">Private</option>
            <option value="public">Public — on the board, notes stay here</option>
          </select>
          <button className="primary" type="submit" disabled={pending === "create"}>
            {pending === "create" ? "Saving…" : "Start tracking"}
          </button>
        </form>
      </section>
      <section className="card list">
        <h2>Your habits</h2>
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
            <input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Name or intention" />
          </label>
          <button className="primary" type="submit">
            Search
          </button>
        </form>
        <div className="filters">
          <label>
            Category
            <select
              value={params.get("category_id") || ""}
              onChange={(event) => setQuery(params, setParams, { category_id: event.target.value }, true)}
            >
              <option value="">All</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Visibility
            <select
              value={params.get("visibility") || ""}
              onChange={(event) => setQuery(params, setParams, { visibility: event.target.value }, true)}
            >
              <option value="">All</option>
              <option value="private">Private</option>
              <option value="public">Public</option>
            </select>
          </label>
          <label>
            Today
            <select
              value={params.get("checked") || ""}
              onChange={(event) => setQuery(params, setParams, { checked: event.target.value }, true)}
            >
              <option value="">All</option>
              <option value="no">Still open</option>
              <option value="yes">Logged</option>
            </select>
          </label>
          <label>
            Sort
            <select
              value={SORTS.some(([id]) => id === sortValue) ? sortValue : "created_at:desc"}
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
        {loading ? <p className="hint">Loading habits…</p> : null}
        {data ? (
          <p className="hint">
            {data.total} {data.total === 1 ? "habit" : "habits"}
          </p>
        ) : null}
        {data && data.habits.length === 0 ? (
          <p className="empty">
            {!params.get("q") && !params.get("category_id") && !params.get("visibility") && !params.get("checked")
              ? "No habits yet. Name one above."
              : "No habits match. Add one, or clear the filters."}
          </p>
        ) : null}
        <div className="habit-list">
          {(data?.habits || []).map((habit) => (
            <HabitCard
              key={habit.id}
              habit={habit}
              to={`/habits/${habit.id}?as_of=${asOf}`}
              logging={pending === `today-${habit.id}`}
              onLogToday={() => logToday(habit)}
            />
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
    </main>
  );
}
