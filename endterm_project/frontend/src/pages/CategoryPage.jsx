import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { deleteCategory, fetchCategory, updateCategory } from "../api/categories.js";
import { fetchHabits } from "../api/habits.js";
import HabitCard from "../components/HabitCard.jsx";
import Pagination from "../components/Pagination.jsx";
import { localISODate } from "../dates.js";
import { useTitle } from "../hooks.js";
import { setQuery } from "../params.js";

export default function CategoryPage() {
  const { categoryId } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [category, setCategory] = useState(null);
  const [habits, setHabits] = useState(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [pending, setPending] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const asOf = localISODate();
  useTitle(category?.name || "Category");

  async function load(isCurrent = () => true) {
    const [nextCategory, nextHabits] = await Promise.all([
      fetchCategory(categoryId),
      fetchHabits({
        category_id: categoryId,
        as_of: asOf,
        page: params.get("page") || "1",
        page_size: "8",
      }),
    ]);
    if (!isCurrent()) return;
    setCategory(nextCategory);
    setHabits(nextHabits);
    setName(nextCategory.name);
    setDescription(nextCategory.description || "");
    setError("");
  }

  useEffect(() => {
    let cancelled = false;
    load(() => !cancelled).catch((err) => {
      if (!cancelled) setError(err.message);
    });
    return () => {
      cancelled = true;
    };
  }, [categoryId, params]);

  async function onSave(event) {
    event.preventDefault();
    setPending("save");
    setError("");
    try {
      const next = await updateCategory(categoryId, { name, description: description || null });
      setCategory(next);
      setEditing(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  async function onDelete() {
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    setPending("delete");
    try {
      await deleteCategory(categoryId);
      navigate("/categories");
    } catch (err) {
      setError(err.message);
      setPending("");
    }
  }

  return (
    <section className="stack">
      <article className="card">
        <p className="eyebrow">Category</p>
        <div className="detail-head">
          <h1 className="compact">{category?.name || "Category"}</h1>
          <div className="detail-actions">
            <button type="button" className="ghost" onClick={() => setEditing((value) => !value)}>
              {editing ? "Cancel" : "Edit"}
            </button>
            <button type="button" className="danger" onClick={onDelete} disabled={pending === "delete"}>
              {confirmDelete ? "Confirm remove" : "Remove"}
            </button>
          </div>
        </div>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        {category && !editing ? <p className="hint">{category.description || "No note on this shelf."}</p> : null}
        {category ? (
          <p className="hint">
            {category.habit_count} {category.habit_count === 1 ? "habit" : "habits"}. Removing the category keeps the habits.
          </p>
        ) : null}
        {editing ? (
          <form onSubmit={onSave}>
            <label htmlFor="edit-category-name">Name</label>
            <input
              id="edit-category-name"
              value={name}
              maxLength={40}
              required
              onChange={(event) => setName(event.target.value)}
            />
            <label htmlFor="edit-category-note">Note</label>
            <textarea
              id="edit-category-note"
              value={description}
              maxLength={200}
              onChange={(event) => setDescription(event.target.value)}
            />
            <button className="primary" type="submit" disabled={pending === "save"}>
              {pending === "save" ? "Saving…" : "Save changes"}
            </button>
          </form>
        ) : null}
      </article>
      <section className="card">
        <div className="section-head">
          <h2>Habits here</h2>
          <Link to={`/habits?category_id=${categoryId}&as_of=${asOf}`}>Open in the full list</Link>
        </div>
        {habits && habits.habits.length === 0 ? <p className="empty">Nothing in this category yet.</p> : null}
        <div className="habit-list">
          {(habits?.habits || []).map((habit) => (
            <HabitCard key={habit.id} habit={habit} to={`/habits/${habit.id}?as_of=${asOf}`} />
          ))}
        </div>
        {habits ? (
          <Pagination
            page={habits.page}
            pages={habits.pages}
            onPage={(page) => setQuery(params, setParams, { page: page === 1 ? "" : String(page) })}
          />
        ) : null}
      </section>
    </section>
  );
}
