import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { createCategory, deleteCategory, fetchCategories } from "../api/categories.js";
import Pagination from "../components/Pagination.jsx";
import { useTitle } from "../hooks.js";
import { setQuery } from "../params.js";

const SORTS = [
  ["name:asc", "Name"],
  ["created_at:desc", "Newest"],
  ["habit_count:desc", "Most habits"],
];

export default function CategoriesPage() {
  const [params, setParams] = useSearchParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [draft, setDraft] = useState(params.get("q") || "");
  useTitle("Categories");

  useEffect(() => {
    setDraft(params.get("q") || "");
  }, [params]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetchCategories(params)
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
  }, [params]);

  async function onCreate(event) {
    event.preventDefault();
    setFormError("");
    setPending("create");
    try {
      await createCategory({ name, description: description || null });
      setName("");
      setDescription("");
      const next = await fetchCategories(params);
      setData(next);
    } catch (err) {
      setFormError(err.message);
    } finally {
      setPending("");
    }
  }

  async function onDelete(category) {
    setPending(`del-${category.id}`);
    setError("");
    try {
      await deleteCategory(category.id);
      const next = await fetchCategories(params);
      setData(next);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  const sortValue = `${params.get("sort") || "name"}:${params.get("order") || "asc"}`;

  return (
    <main className="layout">
      <section className="card composer">
        <h1 className="compact">New category</h1>
        <p className="hint">A shelf for habits. Deleting it leaves the habits, uncategorized.</p>
        <form onSubmit={onCreate}>
          {formError ? (
            <p className="error" role="alert">
              {formError}
            </p>
          ) : null}
          <label htmlFor="category-name">Name</label>
          <input id="category-name" value={name} maxLength={40} required onChange={(event) => setName(event.target.value)} />
          <label htmlFor="category-description">Note</label>
          <textarea
            id="category-description"
            value={description}
            maxLength={200}
            onChange={(event) => setDescription(event.target.value)}
          />
          <button className="primary" type="submit" disabled={pending === "create"}>
            {pending === "create" ? "Saving…" : "Add category"}
          </button>
        </form>
      </section>
      <section className="card">
        <h2>Categories</h2>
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
            <input value={draft} onChange={(event) => setDraft(event.target.value)} />
          </label>
          <button className="primary" type="submit">
            Search
          </button>
        </form>
        <div className="filters">
          <label>
            Sort
            <select
              value={SORTS.some(([id]) => id === sortValue) ? sortValue : "name:asc"}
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
          <button type="button" className="ghost" onClick={() => setParams(new URLSearchParams())}>
            Clear
          </button>
        </div>
        {loading ? <p className="hint">Loading categories…</p> : null}
        {data && data.categories.length === 0 ? <p className="empty">No categories yet.</p> : null}
        <div className="habit-list">
          {(data?.categories || []).map((category) => (
            <article key={category.id} className="habit">
              <Link to={`/categories/${category.id}`} className="habit-open">
                <span>
                  <span className="habit-name">{category.name}</span>
                  <span className="habit-meta">{category.description || "No note"}</span>
                </span>
                <span className="habit-count">
                  <strong>{category.habit_count}</strong>
                  <span>{category.habit_count === 1 ? "habit" : "habits"}</span>
                </span>
              </Link>
              <button
                type="button"
                className="tiny danger"
                disabled={pending === `del-${category.id}`}
                onClick={() => onDelete(category)}
              >
                {pending === `del-${category.id}` ? "Removing…" : "Remove"}
              </button>
            </article>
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
