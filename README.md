**English** | [Português (BR)](README.pt-BR.md) | [Español](README.es.md)

# Roadmap OS

An installable web app for organizing software development and cybersecurity studies. The original frontend was preserved and integrated with a Flask backend that provides authentication, a database and per-user private storage.

## Live demo

**https://matheuzsb.pythonanywhere.com**

> This is a demo environment on a free hosting plan, so it may be temporarily unavailable. Registration is open to anyone: do not use a real password or personal data.

## Screenshots

> The interface is currently in Portuguese.

<p>
  <img src="docs/screenshots/login.png" alt="Login screen" width="48%">
  <img src="docs/screenshots/register.png" alt="Sign-up screen" width="48%">
</p>
<p>
  <img src="docs/screenshots/workspace.png" alt="Workspace with daily routine and 12-month roadmap" width="48%">
  <img src="docs/screenshots/tasks.png" alt="Task management screen" width="48%">
</p>

## Features

- 12-month roadmap, daily routine and progress tracking.
- Agenda, study journal, notes, projects and certifications.
- Question lab, hands-on missions, pentest methodology and references.
- Sign up, log in and log out with a protected session.
- Passwords stored as scrypt hashes (never in plain text).
- Roadmap state persisted in SQLite and isolated per account.
- Authenticated API to load and save state, protected by CSRF.
- Login rate limit of 10 attempts per origin address every 15 minutes, with the IP identifier stored as a hash.
- Backup export and import as JSON.
- Automatic migration of old `localStorage` progress to the first authenticated account.
- Installable PWA; the service worker caches only public icons and never caches authenticated pages or API responses.
- Additional task management with owner-based authorization.

## Tech stack

- **Backend:** Python and Flask 3.
- **Authentication and sessions:** Flask-Login, with password hashing through Werkzeug (scrypt).
- **Forms and CSRF protection:** Flask-WTF (`CSRFProtect`), with email-validator for e-mail validation.
- **Database:** SQLite through Flask-SQLAlchemy (SQLAlchemy 2); configurable through `DATABASE_URL`.
- **Frontend:** HTML, CSS and JavaScript, served as Flask templates and static files.
- **PWA:** web app manifest and service worker.
- **Tests:** pytest.
- **Hosting:** the live demo runs on PythonAnywhere (WSGI); Gunicorn behind an HTTPS proxy is documented for self-hosting.

## Technical decisions

- **Password hashing with scrypt.** Passwords are never stored in plain text; only the hash is saved.
- **Per-account data isolation.** Each account has its own row in `user_states`, identified by `user_id`, and one account's progress is never returned to another.
- **CSRF protection on the authenticated API.** The state API only accepts requests that carry a valid token.
- **Restricted API input.** The API accepts only the state fields the roadmap uses and limits the size of each update.
- **Hardened cookies.** Session and remember-me cookies are `HttpOnly` and `SameSite=Lax`, the `Secure` flag is controlled by `COOKIE_SECURE`, and sessions last 12 hours.
- **Login rate limiting with hashed IPs.** Brute-force attempts are slowed down, and the raw IP address is not stored.
- **Service worker that never caches private data.** Only public icons are cached, so authenticated pages and API responses cannot be served from cache to the wrong person.
- **Secrets outside the code.** `SECRET_KEY` comes from the environment (the app refuses to start without it), `.env` is ignored by Git and `.env.example` documents the variables.
- **Local copy for connection drops.** Changes made offline are kept in the user's local storage and synced when the connection returns; the server database remains the primary source.

## Requirements

- Python 3.12 or higher.
- pip and a virtual environment.
- A modern browser.

## Run locally on Linux

From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

# Generate a key and write it to .env (do this only once).
python -c 'import secrets; from pathlib import Path; Path(".env").write_text("SECRET_KEY=" + secrets.token_urlsafe(48) + "\nCOOKIE_SECURE=false\nDATABASE_URL=sqlite:///roadmap.db\n")'

# Load the variables and start the app.
set -a
source .env
set +a
python run.py
```

Open `http://127.0.0.1:5000`.

The SQLite database is created automatically at `instance/roadmap.db`. That folder is ignored by Git because it contains private user data.

## Tests

With the virtual environment activated:

```bash
pytest -q
```

The tests cover authentication, password hashing, CRUD, task isolation, roadmap state isolation, API validation, login rate limiting, PWA routes and CSRF protection.

## Security and deployment

- Do not expose the Flask development server directly to the internet.
- In production, use Gunicorn behind an HTTPS proxy: `gunicorn --bind 127.0.0.1:8000 run:app`.
- Set a strong, environment-specific `SECRET_KEY`. Keep the `.env` file out of Git and load it into the shell before starting the process.
- Set `COOKIE_SECURE=true` only when the site is served over HTTPS.
- Set `DATABASE_URL` to the production database if you are not using SQLite.
- Back up the database regularly and protect the backup files.
- Never publish `instance/`, `.env` or database files to GitHub.
- The service worker does not cache `/workspace`, `/api/state`, `/login` or any private response.
- The live demo runs on PythonAnywhere with `SECRET_KEY` and `COOKIE_SECURE=true` loaded from an untracked `.env` file.

## PWA and offline mode

The app can be installed from the browser. The service worker keeps only static icons in cache. The roadmap and data sync depend on the server and an authenticated session. If the connection drops while the screen is already open, changes are kept in that user's local storage and sync again when the connection returns. There is no guarantee that the private workspace will open offline after the browser is closed and reloaded.

## Project structure

```text
app/
  __init__.py
  models.py
  routes.py
  static/
    icon-192.png
    icon-512.png
    manifest.webmanifest
    sw.js
  templates/
    dashboard.html
    edit_task.html
    login.html
    register.html
    roadmap.html
docs/
  screenshots/
tests/
  test_app.py
instance/             # created at runtime; do not commit
run.py
requirements.txt
```

## Data and privacy

Each account has its own row in `user_states`, identified by `user_id`. The API accepts only the state fields used by the roadmap and limits the size of each update. One account's progress is never returned to another account.

Local storage is used as a temporary per-user copy and as support during a connection interruption. The server database is the primary source when available.

## Note on question generation

The original dynamic question generator relied on an API available only inside the Claude environment. That external integration is not part of this installation; the questions and labs already included remain available.

## License

Released under the [MIT License](LICENSE).
