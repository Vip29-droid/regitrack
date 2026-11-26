# Deploying RegiTrack to Render

Render has no managed MySQL, so the database lives on a free external MySQL host
and the web app lives on Render.

## 1. Create a MySQL database (pick one)
- **Aiven for MySQL** (free plan) – real MySQL, easiest.
- **TiDB Cloud Serverless** – MySQL-compatible, free tier.

Create an empty database (e.g. `registrar_document_system`) and note the
**host, port, user, password, database name**.

## 2. Push this folder to GitHub
(`.env` is git-ignored – never commit real passwords.)

## 3. Create the Render service
Render dashboard -> New -> **Blueprint** -> pick your repo (it reads `render.yaml`).
Fill in the 5 values it asks for:

| Variable | Value |
|---|---|
| DB_HOST | host from step 1 |
| DB_PORT | port from step 1 (Aiven is NOT 3306) |
| DB_USER | user from step 1 |
| DB_PASSWORD | password from step 1 |
| DB_NAME | database name from step 1 |

`SECRET_KEY` is generated automatically, `DB_SSL=1` is already set.

## 4. Deploy
On every start Render runs `python init_db.py`, which creates all tables and the
starter data **only if the database is empty**, then starts gunicorn.
Check `https://YOUR-APP.onrender.com/health/database` -> `{"database":"connected"}`.

## Notes
- Starter accounts from your data: `admin@regitrack.edu.ph`, `registrar@email.com`,
  `sam@email.com`, `jane@email.com`. Change those passwords before real use.
- Free Render services sleep after inactivity; the first load can take ~1 minute.
- Without a manual Start Command, Render's default Python start command also works,
  but use the one in `render.yaml`.
