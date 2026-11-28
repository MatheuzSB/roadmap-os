**English** | [Português (BR)](README.pt-BR.md) | [Español](README.es.md)

# Roadmap OS

An installable web app for organizing software development and cybersecurity studies. The original frontend was preserved and integrated with a Flask backend that provides authentication, a database and per-user private storage.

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
