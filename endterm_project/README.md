# Streakline

A habit tracker with accounts. You sign up, group habits into categories, and log one check-in per day. MySQL computes the current streak and the longest streak from those dates. A habit can stay private or be published to a board that shows the dates and hides the notes.

This extends the midterm tracker in the sibling `midterm` folder. The streak rule is the same. Accounts, categories, and the public board are new.

Three containers share one Docker network:

- **frontend** — React app, served by nginx
- **backend** — FastAPI
- **db** — MySQL 8.4

```mermaid
flowchart LR
  browser[Browser] --> frontend[frontend :8080]
  postman[Postman] --> backend[backend :3000]
  frontend -->|/api| backend
  backend --> db[(MySQL)]
```

The page talks to nginx, which proxies `/api/` to FastAPI. Postman talks to FastAPI directly. FastAPI uses SQLAlchemy against MySQL on the `habitnet` network.

## Run

Install [Docker](https://docs.docker.com/get-docker/) with Compose. From this folder:

```bash
cp .env.example .env
```

Replace both passwords in `.env`. Do not commit that file. There is no seeded account and no password in the image.

```bash
docker compose up --build
```

When the containers are healthy:

- UI: http://localhost:8080
- API: http://localhost:3000
- OpenAPI: http://localhost:3000/docs

The first start creates the database and tables. Later starts keep the data.

Stop with `Ctrl+C`, or from another terminal:

```bash
docker compose down
```

That keeps the database. To drop it as well:

```bash
docker compose down -v
```

`init.sql` runs only on an empty volume, so a schema change needs `docker compose down -v` before the next `up`.

## Who sees what

A guest can read the home page and the public board. Creating a habit, opening `/habits`, `/categories`, or `/account` sends them to log in. The address they asked for is kept in `next` and restored after sign-in.

A signed-in person gets a desk with today's counts, their habits and categories, check-in notes, and account settings. The same `/` route shows the desk instead of the guest introduction. Filters, search, sort, and page live in the URL, so a reload keeps the view.

Register on the Sign up page. The app stores a session in the httpOnly cookie `streakline_session` (14 days, `SameSite=Lax`). The API also accepts `Authorization: Bearer`. The React app never stores the token.

## Data

| Model | Relationships |
| --- | --- |
| User | owns categories, habits, and sessions |
| Category | belongs to one user; has many habits |
| Habit | belongs to one user; optional category; has many check-ins; `private` or `public` |
| Check-in | belongs to one habit; one row per habit per date |
| Session | belongs to one user; stores a hash of the token |

Deleting a user removes their categories, habits, check-ins, and sessions. Deleting a habit removes its check-ins. Deleting a category leaves the habits and clears `category_id`.

Category names are unique per user, case-insensitive. Check-in dates are unique per habit. Emails are unique.

## Streaks

Consecutive dates form a run. The current streak is the run that reaches today or yesterday. Two missed days reset it to 0. The longest streak is the best run in the history. Both are counted in MySQL from the check-in dates. `as_of` is the day "today" means: the page sends the browser's local date, and Postman uses UTC.

## API and Postman

Every route, query parameter, and error is in [docs/API.md](docs/API.md). Interactive docs are at `/docs`.

Import `postman/Streakline.postman_collection.json` and run the collection from the top while the stack is up. It registers a new account on each run. It does not depend on a user that already exists.

## Defense walkthrough

1. Open http://localhost:8080 logged out. The home page has no habit form. Explore is readable.
2. Sign up. The desk replaces the guest home. Create a category, then a habit in that category.
3. Log today with a note, then **Log the last 5 days**. The current streak becomes 5.
4. Edit the habit and set it to public. Search the ledger for the note. Reload: the `q` parameter is still in the address.
5. Log out. Open the habit on the board. The dates are there. The note is not.
6. Sign up as someone else. Their habit list is empty. The first person's habit page is not editable from this account.
7. In Postman, run the collection. Open http://localhost:3000/docs and `docs/API.md` beside it.
