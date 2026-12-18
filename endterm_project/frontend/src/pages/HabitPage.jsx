import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { fetchCategories } from "../api/categories.js";
import { createCheckin, deleteCheckin, fetchCheckins, updateCheckin } from "../api/checkins.js";
import { deleteHabit, fetchHabit, fetchStats, updateHabit } from "../api/habits.js";
import Pagination from "../components/Pagination.jsx";
import StreakPanel from "../components/StreakPanel.jsx";
import { addDays, prettyDate } from "../dates.js";
import { useAsOf, useTitle } from "../hooks.js";
import { setQuery } from "../params.js";

export default function HabitPage() {
  const { habitId } = useParams();
  const navigate = useNavigate();
  const [params, setParams, asOf] = useAsOf();
  const [habit, setHabit] = useState(null);
  const [stats, setStats] = useState(null);
  const [ledger, setLedger] = useState(null);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState("");
  const [pending, setPending] = useState("");
  const [editing, setEditing] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editVisibility, setEditVisibility] = useState("private");
  const [editCategory, setEditCategory] = useState("");
  const [checkDate, setCheckDate] = useState("");
  const [note, setNote] = useState("");
  const [draftQuery, setDraftQuery] = useState(params.get("q") || "");
  const [drafts, setDrafts] = useState({});
  useTitle(habit?.name || "Habit");

  useEffect(() => {
    setDraftQuery(params.get("q") || "");
  }, [params]);

  useEffect(() => {
    if (asOf) setCheckDate(asOf);
  }, [asOf, habitId]);

  async function load(isCurrent = () => true) {
    const [nextHabit, nextStats, nextLedger, nextCategories] = await Promise.all([
      fetchHabit(habitId, asOf),
      fetchStats(habitId, asOf),
      fetchCheckins(habitId, params),
      fetchCategories({ page: "1", page_size: "50", sort: "name", order: "asc" }),
    ]);
    if (!isCurrent()) return;
    setHabit(nextHabit);
    setStats(nextStats);
    setLedger(nextLedger);
    setCategories(nextCategories.categories);
    const nextDrafts = {};
    nextLedger.checkins.forEach((checkin) => {
      nextDrafts[checkin.id] = { checked_on: checkin.checked_on, note: checkin.note || "" };
    });
    setDrafts(nextDrafts);
    setError("");
  }

  useEffect(() => {
    if (!asOf) return undefined;
    let cancelled = false;
    load(() => !cancelled).catch((err) => {
      if (!cancelled) setError(err.message);
    });
    return () => {
      cancelled = true;
    };
  }, [habitId, asOf, params]);

  function startEdit() {
    if (!habit) return;
    setEditName(habit.name);
    setEditDescription(habit.description || "");
    setEditVisibility(habit.visibility);
    setEditCategory(habit.category ? String(habit.category.id) : "");
    setEditing(true);
    setConfirmDelete(false);
    setError("");
  }

  async function onSave(event) {
    event.preventDefault();
    setPending("edit");
    setError("");
    try {
      await updateHabit(
        habitId,
        {
          name: editName,
          description: editDescription || null,
          visibility: editVisibility,
          category_id: editCategory ? Number(editCategory) : null,
        },
        asOf,
      );
      setEditing(false);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  async function onDelete() {
    if (!confirmDelete) {
      setConfirmDelete(true);
      setEditing(false);
      return;
    }
    setPending("delete");
    setError("");
    try {
      await deleteHabit(habitId);
      navigate("/habits");
    } catch (err) {
      setError(err.message);
      setPending("");
      setConfirmDelete(false);
    }
  }

  async function onCheckin(event) {
    event.preventDefault();
    setPending("checkin");
    setError("");
    try {
      await createCheckin(habitId, { checked_on: checkDate, note: note || null });
      setNote("");
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  async function logRecent() {
    setPending("run");
    setError("");
    try {
      const dates = [0, 1, 2, 3, 4].map((offset) => addDays(asOf, -offset));
      await Promise.all(
        dates.map(async (day) => {
          try {
            await createCheckin(habitId, { checked_on: day });
          } catch (err) {
            if (err.status !== 409) throw err;
          }
        }),
      );
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  async function saveCheckin(checkin) {
    const draft = drafts[checkin.id];
    setPending(`save-${checkin.id}`);
    setError("");
    try {
      await updateCheckin(habitId, checkin.id, {
        checked_on: draft.checked_on,
        note: draft.note || null,
      });
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  async function removeCheckin(checkinId) {
    setPending(`del-${checkinId}`);
    setError("");
    try {
      await deleteCheckin(habitId, checkinId);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending("");
    }
  }

  const loggedOnFormDate = Boolean(stats?.checkins.some((checkin) => checkin.checked_on === checkDate));

  return (
    <article className="card detail">
      <header className="detail-head">
        <div>
          <p className="eyebrow">Your habit</p>
          <h1 className="compact">{habit?.name || "Habit"}</h1>
          {habit && !editing ? (
            <>
              <div className="pills">
                <span className={habit.visibility === "public" ? "pill live" : "pill"}>
                  {habit.visibility === "public" ? "Public" : "Private"}
                </span>
                {habit.category ? (
                  <Link className="pill" to={`/categories/${habit.category.id}`}>
                    {habit.category.name}
                  </Link>
                ) : (
                  <span className="pill">No category</span>
                )}
              </div>
              {habit.description ? <p className="hint">{habit.description}</p> : null}
            </>
          ) : null}
        </div>
        <div className="detail-actions">
          <button type="button" className="ghost" onClick={() => (editing ? setEditing(false) : startEdit())}>
            {editing ? "Cancel" : "Edit"}
          </button>
          <button type="button" className="danger" onClick={onDelete} disabled={pending === "delete"}>
            {confirmDelete ? "Confirm remove" : "Remove"}
          </button>
        </div>
      </header>

      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}

      {editing ? (
        <form className="edit-habit" onSubmit={onSave}>
          <label htmlFor="edit-name">Name</label>
          <input id="edit-name" value={editName} maxLength={120} required onChange={(event) => setEditName(event.target.value)} />
          <label htmlFor="edit-description">Intention</label>
          <textarea
            id="edit-description"
            value={editDescription}
            maxLength={500}
            onChange={(event) => setEditDescription(event.target.value)}
          />
          <label htmlFor="edit-category">Category</label>
          <select id="edit-category" value={editCategory} onChange={(event) => setEditCategory(event.target.value)}>
            <option value="">No category</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
          <label htmlFor="edit-visibility">Visibility</label>
          <select id="edit-visibility" value={editVisibility} onChange={(event) => setEditVisibility(event.target.value)}>
            <option value="private">Private</option>
            <option value="public">Public — dates on the board, notes stay private</option>
          </select>
          <button className="primary" type="submit" disabled={pending === "edit"}>
            {pending === "edit" ? "Saving…" : "Save changes"}
          </button>
        </form>
      ) : null}

      <StreakPanel stats={stats} asOf={asOf} onPickDate={setCheckDate} />

      <div className="actions">
        <button type="button" className="ghost" onClick={logRecent} disabled={pending === "run" || !habit}>
          {pending === "run" ? "Logging…" : "Log the last 5 days"}
        </button>
      </div>

      <h3>Log a day</h3>
      <form className="checkin" onSubmit={onCheckin}>
        <label htmlFor="check-date">Date</label>
        <input
          id="check-date"
          type="date"
          min="2000-01-01"
          max={asOf}
          value={checkDate}
          onChange={(event) => setCheckDate(event.target.value)}
          required
        />
        <label htmlFor="check-note">Note</label>
        <input
          id="check-note"
          value={note}
          maxLength={280}
          placeholder="Optional. This stays private."
          onChange={(event) => setNote(event.target.value)}
        />
        <button className="primary" type="submit" disabled={pending === "checkin" || loggedOnFormDate || !habit}>
          {loggedOnFormDate ? "Already logged" : pending === "checkin" ? "Saving…" : "Log check-in"}
        </button>
      </form>

      <h3>Ledger</h3>
      <p className="hint">Search and page the notes. The calendar above still uses the full history.</p>
      <form
        className="search-line"
        onSubmit={(event) => {
          event.preventDefault();
          setQuery(params, setParams, { q: draftQuery.trim() }, true);
        }}
      >
        <label>
          Note contains
          <input value={draftQuery} onChange={(event) => setDraftQuery(event.target.value)} />
        </label>
        <label>
          From
          <input
            type="date"
            value={params.get("from") || ""}
            onChange={(event) => setQuery(params, setParams, { from: event.target.value }, true)}
          />
        </label>
        <label>
          To
          <input
            type="date"
            value={params.get("to") || ""}
            onChange={(event) => setQuery(params, setParams, { to: event.target.value }, true)}
          />
        </label>
        <label>
          Order
          <select
            value={params.get("order") || "desc"}
            onChange={(event) => setQuery(params, setParams, { sort: "checked_on", order: event.target.value }, true)}
          >
            <option value="desc">Newest first</option>
            <option value="asc">Oldest first</option>
          </select>
        </label>
        <button className="primary" type="submit">
          Search
        </button>
      </form>
      {ledger && ledger.checkins.length === 0 ? <p className="hint">No check-ins in this view.</p> : null}
      <div className="ledger">
        {(ledger?.checkins || []).map((checkin) => {
          const draft = drafts[checkin.id] || { checked_on: checkin.checked_on, note: checkin.note || "" };
          return (
            <form
              key={checkin.id}
              className="ledger-row"
              onSubmit={(event) => {
                event.preventDefault();
                saveCheckin(checkin);
              }}
            >
              <input
                type="date"
                min="2000-01-01"
                max={asOf}
                aria-label={`Date for ${prettyDate(checkin.checked_on)}`}
                value={draft.checked_on}
                onChange={(event) =>
                  setDrafts((current) => ({
                    ...current,
                    [checkin.id]: { ...draft, checked_on: event.target.value },
                  }))
                }
                required
              />
              <input
                aria-label={`Note for ${prettyDate(checkin.checked_on)}`}
                value={draft.note}
                maxLength={280}
                placeholder="No note"
                onChange={(event) =>
                  setDrafts((current) => ({
                    ...current,
                    [checkin.id]: { ...draft, note: event.target.value },
                  }))
                }
              />
              <button className="tiny" type="submit" disabled={pending === `save-${checkin.id}`}>
                {pending === `save-${checkin.id}` ? "Saving…" : "Save"}
              </button>
              <button
                className="tiny danger"
                type="button"
                disabled={pending === `del-${checkin.id}`}
                onClick={() => removeCheckin(checkin.id)}
              >
                {pending === `del-${checkin.id}` ? "Removing…" : "Remove"}
              </button>
            </form>
          );
        })}
      </div>
      {ledger ? (
        <Pagination
          page={ledger.page}
          pages={ledger.pages}
          onPage={(page) => setQuery(params, setParams, { page: page === 1 ? "" : String(page) })}
        />
      ) : null}
    </article>
  );
}
