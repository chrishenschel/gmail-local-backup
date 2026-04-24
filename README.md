# Gmail Backup Web App

A Dockerized Gmail backup and search application.

It connects to one Gmail account via OAuth, downloads messages as `.eml`, stores original attachments, indexes content in SQLite (FTS5), and serves a web UI for search and inspection.

## Project Status

This app was vibe-coded with Cursor and is currently working as intended for its target workflow (single-account Gmail backup + local search).

## Features

- OAuth-based Gmail authentication
- Incremental sync from Gmail API
- Local message storage as `.eml`
- Attachment extraction and file serving
- Full-text search over indexed message data (SQLite FTS5)
- Folder filtering, sync status, and sync logs

## Architecture

- **Backend:** FastAPI (`/api/*`) + Gmail integration + SQLite
- **Frontend:** React app compiled to static assets and served by the backend container
- **Storage:** Local `data/` directory mounted into the container

## Prerequisites

- Docker + Docker Compose
- A Google Cloud project with Gmail API enabled
- OAuth client credentials for a web application

## Quick Start

1. Create your env file:
   - `cp .env.example .env`
2. Fill required OAuth values in `.env`:
   - `GMAIL_CLIENT_ID`
   - `GMAIL_CLIENT_SECRET`
   - `GMAIL_REDIRECT_URI` (default: `http://localhost:8000/api/auth/callback`)
3. Start the application:
   - `docker compose up --build`
4. Open:
   - App + API: `http://localhost:8000`
5. Connect Gmail from the UI when prompted.

## Environment Variables

Current variables in `.env.example`:

- `GMAIL_CLIENT_ID`: Google OAuth client ID
- `GMAIL_CLIENT_SECRET`: Google OAuth client secret
- `GMAIL_REDIRECT_URI`: OAuth callback URL
- `APP_ACCOUNT_EMAIL`: account target (`me` is valid)
- `DATA_DIR`: local data root (`./data` by default)
- `SYNC_BATCH_SIZE`: Gmail page size / sync chunk size
- `IGNORE_LABELS`: comma-separated labels to skip (for example `spam,trash`)

## Google OAuth Setup

Use this once to create credentials and configure consent.

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project.
3. Enable Gmail API:
   - APIs & Services -> Library -> `Gmail API` -> Enable
4. Configure OAuth consent screen:
   - APIs & Services -> OAuth consent screen
   - Choose `External` (or `Internal` for Workspace-only use)
   - Fill required app info
   - Add your Google account as a Test user while in testing mode
5. Create OAuth client credentials:
   - APIs & Services -> Credentials -> Create Credentials -> OAuth client ID
   - Type: `Web application`
   - Authorized redirect URI: `http://localhost:8000/api/auth/callback`
6. Copy generated values into `.env`:
   - Client ID -> `GMAIL_CLIENT_ID`
   - Client secret -> `GMAIL_CLIENT_SECRET`
   - Redirect URI -> `GMAIL_REDIRECT_URI`

### Required Scope

- `https://www.googleapis.com/auth/gmail.readonly`

This project intentionally uses read-only Gmail access.

### Do You Need Google Verification?

- For personal/private use, usually **no** if the app stays in testing mode and only listed test users authenticate.
- For broader external production use, Google may require additional verification.

## First-Time Authorization Flow

1. Open `http://localhost:8000`.
2. Start the in-app **Connect Gmail** flow.
3. Approve consent in Google.
4. Google redirects to `/api/auth/callback?code=...`.
5. Tokens are persisted to `data/auth/token.json`.

## API Overview

All API routes are under `/api`.

### Auth

- `GET /api/auth/status`
- `GET /api/auth/start`
- `GET /api/auth/callback?code=...`

### Sync

- `POST /api/sync/run`
- `POST /api/sync/stop`
- `GET /api/sync/status`
- `GET /api/sync/logs`

### Messages and Files

- `GET /api/messages?q=invoice&sender=billing@example.com&folder=inbox&has_attachment=true`
- `GET /api/messages/{gmail_id}`
- `GET /api/folders`
- `GET /api/files/attachment/{attachment_id}`

### Health

- `GET /healthz`

## Data Layout

Persistent data lives under `data/`:

- `gmail_backup.db`: SQLite database and search index
- `auth/token.json`: OAuth token and refresh token state
- `eml/`: stored message sources
- `attachments/`: extracted original attachments

Example paths:

- EML: `data/eml/<folder>/<YYYY-MM>/<gmail_id>.eml`
- Attachment: `data/attachments/<folder>/<gmail_id>/<original_filename>`

## Backup and Restore

- **Backup:** copy the entire `data/` directory.
- **Restore:** place the `data/` directory back in the project root and restart containers.

## Security Notes

- Never commit `.env` with real credentials.
- Treat `data/auth/token.json` as sensitive.
- The OAuth scope is read-only, but token files still grant mailbox read access.

## Troubleshooting

- **OAuth redirect URI mismatch:** ensure Google Cloud and `.env` use exactly the same callback URL.
- **Not authenticated after connect:** verify test user is added on OAuth consent screen when app is in testing mode.
- **API errors about Gmail access:** confirm Gmail API is enabled in Google Cloud.
- **No new messages in sync:** check `GET /api/sync/logs` and `GET /api/sync/status`.

