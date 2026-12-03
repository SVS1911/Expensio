# Expense Tracker

Expense Tracker is a personal and travel expense web app. The React/Vite frontend talks to a FastAPI backend. MongoDB stores accounts, expenses, travel companions, spending limits, and notifications. Passwords are Argon2-hashed; the browser stores a signed session token.

## Features

- Register and sign in; edit or permanently delete your profile.
- Create, search, filter, edit, and delete regular and travel expenses.
- Set cumulative spending limits for regular and travel expenses.
- Add travel companions with a name, email, and optional PNG, JPEG, or WebP photo (up to 5 MB).
- Select a companion to view their contact details and assigned expenses.
- Choose from two color palettes, each available in light or dark mode.
- View in-app notifications and optionally email travel expense summaries.

## Requirements

- Windows, macOS, or Linux.
- Node.js 20 or newer and npm.
- Python 3.10 or newer.
- MongoDB 6.0 or newer running locally, or a free [MongoDB Atlas](https://www.mongodb.com/atlas) cluster.

For local development install MongoDB Community Edition and start the `mongod` service (default port `27017`), or run it with Docker:

```sh
docker run -d --name expensio-mongo -p 27017:27017 -v expensio-mongo:/data/db mongo:7
```

Do not expose a development MongoDB instance to the public internet.

## Run locally

Run all commands from the repository root.

### 1. Start MongoDB

Start `mongod` (or the Docker container above) and confirm that it accepts connections, for example with `mongosh mongodb://localhost:27017`. No manual database or collection setup is needed: the API creates the database, collections, and indexes on first use.

### 2. Create and configure `.env`

In Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

On macOS/Linux:

```sh
cp .env.example .env
```

Open `.env` and set `MONGODB_URI` (and optionally `MONGODB_DATABASE`). Set `JWT_SECRET` to a private, random value at least 32 characters long. Keep `.env` private and never commit real passwords or secrets.

Example connection strings:

```text
mongodb://localhost:27017
mongodb://appuser:your-password@localhost:27017/?authSource=admin
mongodb+srv://appuser:your-password@cluster0.example.mongodb.net/?retryWrites=true&w=majority
```

### 3. Install frontend dependencies

Install the JavaScript packages from the lock file:

```sh
npm ci
```

### 4. Create and activate a Python environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, follow your organization's policy for local scripts or call the environment interpreter directly using `.\.venv\Scripts\python.exe`.

macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
```

### 5. Install API dependencies

With the virtual environment active:

```sh
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 6. Start the frontend and API

Start both development servers together:

```sh
npm run dev
```

Open [http://localhost:5173](http://localhost:5173), then register an account. The frontend is served by Vite; the API runs at [http://localhost:8000](http://localhost:8000). FastAPI creates the required MongoDB indexes on startup (MongoDB creates the database and collections automatically on first write).

Check the API/database connection at [http://localhost:8000/api/health](http://localhost:8000/api/health). Keep the terminal open while using the app. Press `Ctrl+C` to stop both development servers.

### Optional: run frontend and API separately

Use two terminals from the project root. Activate the Python virtual environment in the API terminal.

API terminal:

```sh
npm run dev:api
```

Frontend terminal:

```sh
npm run dev:client
```

Vite proxies API requests to `localhost:8000`. Set `VITE_API_URL` only if you host the frontend and API on separate origins; it is a frontend build-time setting.

## Commands at a glance

| Purpose | Command |
| --- | --- |
| Install frontend dependencies | `npm ci` |
| Create Python virtual environment (Windows) | `python -m venv .venv` |
| Activate Python environment (Windows PowerShell) | `.\.venv\Scripts\Activate.ps1` |
| Create Python virtual environment (macOS/Linux) | `python3 -m venv .venv` |
| Activate Python environment (macOS/Linux) | `source .venv/bin/activate` |
| Install API dependencies | `python -m pip install -r requirements.txt` |
| Run frontend and API | `npm run dev` |
| Run only the API | `npm run dev:api` |
| Run only the frontend | `npm run dev:client` |
| Build frontend for production | `npm run build` |
| Check Python syntax | `python -m compileall -q server scripts tests` |
| Install test dependencies | `python -m pip install -r requirements-dev.txt` |
| Run API tests (in-memory MongoDB mock) | `python -m unittest discover -s tests -v` |
| Import legacy JSON data | `npm run migrate:json` |
| Copy previous SQLite data into MongoDB | `npm run migrate:sqlite` |
| Copy previous SQL Server data into MongoDB | `npm run migrate:sqlserver` |
| Run the built app/API | `npm start` |

The development server serves the frontend at `http://localhost:5173`; the API health check is at `http://localhost:8000/api/health`.

## MongoDB settings

The API reads the following settings from `.env`:

| Variable | Purpose |
| --- | --- |
| `MONGODB_URI` | MongoDB connection string used by the API (required). |
| `MONGODB_DATABASE` | Database used by the app; defaults to `expensio`. |
| `JWT_SECRET` | Private token-signing secret; required and at least 32 characters. |
| `CORS_ORIGINS` | Comma-separated allowed browser origins; defaults to `http://localhost:5173`. |

Data is stored in five collections: `users`, `expenses`, `travelers`, `user_settings`, and `notifications`. Documents use string UUIDs as `_id`, and money amounts are stored as integer cents so totals and spending-limit checks are exact. Deleting a profile removes that user's documents from every collection.

For production, enable authentication and TLS on MongoDB (Atlas does this by default), use a least-privilege database user that only has `readWrite` on the app database, restrict network access, and configure backups.

## Existing data migration

Back up both the source and destination databases before migration. None of the migration scripts deletes or edits its source data, and each skips documents that already exist in MongoDB.

### Import legacy `db.json`

If the repository contains a legacy `db.json` export, configure `.env` and MongoDB first, then run:

```sh
npm run migrate:json
```

This imports accounts, expenses, and travelers, hashes legacy passwords, and records the source-file hash in MongoDB to avoid repeating the same import. The JSON file remains unchanged. It may contain plaintext passwords; protect it and do not reuse those passwords for a public deployment. Update imported travelers' email addresses in the Travel page before sending summaries.

### Migrate an existing SQL Server database

If you were running the previous SQL Server version of this app, keep its old `SQLSERVER_CONNECTION_STRING` in `.env` temporarily, add `MONGODB_URI`, install `pyodbc` (`python -m pip install pyodbc`, plus ODBC Driver 18), and run:

```sh
npm run migrate:sqlserver
```

Users (including password hashes, so existing logins keep working), travelers, spending limits, expenses, and notifications are copied. Review the printed counts, then remove the SQL Server settings from `.env`.

### Migrate a previous SQLite database

Stop the old application and make a backup copy of the SQLite database first. Configure `.env` to connect to MongoDB, then run:

```sh
npm run migrate:sqlite
```

The default SQLite source is `server/expense_tracker.db`. To choose another source file, set `LEGACY_SQLITE_PATH` in the environment before running the command. The script copies users, travelers, settings, expenses, and notifications. Review the printed counts and verify the imported accounts and expenses before retiring the old database.

## Using the app

1. Register or sign in.
2. Add regular expenses on **Expenses** or travel expenses on **Travel**. A travel expense must be assigned to a saved companion.
3. Add a travel companion's name and email and optionally a PNG, JPEG, or WebP photo no larger than 5 MB. Adding someone with an existing name updates that companion's email; a newly selected photo replaces their current photo.
4. Select a companion or their row in **Spend by person** to open their contact and assigned expense details. Close the dialog with its close button, by clicking outside, or with `Esc`.
5. On **Profile**, choose one of seven palettes and either light or dark mode. The selection applies across the app and is saved in the current browser. Palettes include the original violet, pink, and yellow colors, ivory and charcoal, muted yellow beige and royal blue, lime yellow and orange, bronze and pearl, deep ruby and seafoam, and yellow and sage.
6. Set regular and travel spending limits on their overview pages. Limits apply to the cumulative total of saved expenses, not to an individual month.
7. Edit your account on **Profile**. Deleting your profile requires confirmation and permanently removes that user's expenses, companions, spending limits, and notifications.

Expense date filters only control which expenses are shown; they never delete expense history. Expense pages initially show the last 20 calendar days including today. Change or clear the date range to view older records.

## Email summaries

In-app notifications work without SMTP. To send an itemized travel expense summary to a companion, fill in these values in `.env`, then restart the API:

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your-smtp-username
SMTP_PASSWORD=your-smtp-password
MAIL_FROM=expenses@example.com
SMTP_USE_TLS=
SMTP_START_TLS=
```

The API automatically uses implicit TLS on port `465` and STARTTLS on other ports, including `587`. Leave both TLS override values blank for automatic selection. For a nonstandard mail server, set either `SMTP_USE_TLS` or `SMTP_START_TLS` to `true` or `false`; explicitly enabling both is invalid. If SMTP is missing or misconfigured, in-app notifications continue to work and the API reports an email configuration or delivery error.

## Build and verification

Run the frontend production build:

```sh
npm run build
```

Check Python syntax:

```sh
python -m compileall -q server scripts tests
```

Run the API tests (they use an in-memory MongoDB mock, so no live database is needed):

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

For an end-to-end check against a real database, start MongoDB and the API, open `/api/health`, register a test account, and create and retrieve an expense.

## Production run on a local server

To run the built application without the development server:

1. Configure production `MONGODB_URI`, `MONGODB_DATABASE`, `JWT_SECRET`, and any SMTP settings in the host environment.
2. Install Node.js, Python, and the Python dependencies as described above.
3. Build the frontend:

   ```sh
   npm ci
   npm run build
   ```

4. Start FastAPI from the repository root:

   ```sh
   npm start
   ```

5. Open the configured host and port (default `http://localhost:8000`). FastAPI serves the compiled frontend from `dist`.

Before exposing the app outside your machine, use HTTPS through a trusted reverse proxy, set `CORS_ORIGINS` to the app's origin, secure MongoDB with authentication, TLS, and a least-privilege user, restrict database network access, and configure database backups. Do not expose a development server or MongoDB directly to the public internet.

## Troubleshooting

- **API cannot connect to MongoDB:** Check that `mongod` is running, the host/port in `MONGODB_URI`, credentials and `authSource`, firewall rules, and (for Atlas) that your IP address is on the access list. Requests fail with a 503 "database is unavailable" message while MongoDB cannot be reached.
- **The app is not reachable:** Confirm `npm run dev` is running and check `http://localhost:8000/api/health`.
- **Email summaries fail:** Confirm SMTP host, port, TLS mode, username/password, sender address, and outbound network access. Email is optional.
