# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Python 3.13 project managed with `uv` (`uv.lock`, `pyproject.toml`); `requirements.txt` is a `uv export` of the same lock.

- Install dependencies: `uv sync`
- Run the dev server with reload: `uv run fastapi dev main.py`
- Run in production mode: `uv run fastapi run main.py`
- Interactive API docs once the server is up: `/docs` (Swagger UI), `/redoc`, raw spec at `/openapi.json`
- Configuration comes from `src/core/config.py` (`settings`). The `APP_ENV` environment variable selects the env file: `dev` (default) reads the root `.env.dev`, `production` reads `.env.production`. Any other value fails at import. Real environment variables always override the file, so on FastAPI Cloud the platform's variables are used (no file is uploaded). Required keys: `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_DATABASE`, `SECRET_KEY` (no silent port fallback; the value must come from the env file or the platform). Optional: `MYSQL_PASSWORD` (default empty), `MYSQL_SSL` (default false; set `true` for Aiven). `DATABASE_URL` is derived from the `MYSQL_*` keys (password URL-encoded), not set directly. Optional: `ACCESS_TOKEN_EXPIRE_MINUTES` (default 15), `REFRESH_TOKEN_EXPIRE_DAYS` (default 7). Both env files are git-ignored (`.env.*`) and hold real values; `.env.production` is a local copy, the deployed values live on the platform. The app fails at import if a required key is missing. Don't hardcode values in code.

Migrations (Alembic, config in `alembic/env.py`, URL from `settings.DATABASE_URL`):
- Apply all migrations to MySQL: `powershell -ExecutionPolicy Bypass -File scripts\migrate.ps1` for dev, or `... -File scripts\migrate.ps1 -AppEnv production` for production (sets `APP_ENV`, checks the connection, runs `alembic upgrade head`; create the database first with `scripts/setup_database.sql`).
- To run anything against production config locally, prefix with `APP_ENV=production` (for example `APP_ENV=production uv run alembic upgrade head`). Default is dev.
- Or apply by hand: `uv run alembic upgrade head`. `scripts/schema_mysql.sql` is the same DDL as a plain SQL file, generated with `--sql`.
- Create a migration after changing models: `uv run alembic revision --autogenerate -m "message"`, then review the generated file
- Preview SQL without connecting: `uv run alembic upgrade head --sql`
- Autogenerate against another database for one run: `uv run alembic -x url=sqlite:///path/to.db revision --autogenerate -m "..."`

Bootstrap the first super_admin (the only account that can create admins; it must change its password at first login):
- Automatic: at startup (`lifespan` in `main.py`), if no super_admin exists, the app creates `root@example.ma` with a generated temporary password and logs it once (`Super admin created: ...`). No environment variables are needed. Startup does nothing once a super_admin exists.
- Manual: `uv run python -m scripts.create_super_admin --email root@example.ma --nom Nom --prenom Prenom` (prints a temporary password once).

There is currently no test runner, linter, or formatter configured (no pytest/ruff in dependencies, no test directory). Add the tooling to `pyproject.toml` before assuming any test or lint command.

## Architecture

- `main.py` is the only app entry point. It creates the `FastAPI()` instance and mounts `public` and `private` routers.
- Routers live under `src/routers/` in two packages, `public/` and `private/`. Each package's `__init__.py` aggregates its sub-routers into one module-level `router`. Import as `from src.routers import private, public`.
  - `public/inscription.py`: `POST /auth/inscription/adherent` (public adherent self-registration).
  - `public/auth.py`: `POST /auth/adherent/login` and `POST /auth/admin/login` (JSON body `{"email", "password"}`). Each accepts only its own role: the other role gets 403 with the right password and 401 with the wrong one. Both return only `access_token` and `refresh_token`. The first-login flag is read from `GET /compte/moi` (`doit_changer_mot_de_passe`). `POST /auth/refresh` (JSON `{"refresh_token"}`) rotates the pair; `POST /auth/logout` (same body) revokes it and returns 204. There is no generic `/auth/login`; don't add one.
  - `private/compte.py`: `GET /compte/moi`, `POST /compte/changer-mot-de-passe`. Uses `CurrentUser`, so it works during the forced password change.
  - `private/admin.py`: `POST /admin/utilisateurs` creates an adherent with a temporary password. Admins and super_admins only; the request body can't set a role.
  - `private/inscription.py`: `POST /auth/inscription/admin` creates an admin with a temporary password. super_admin only.
- The folder is the auth rule. Everything in `public/` needs no access token. Everything in `private/` requires one: `private/__init__.py` sets `dependencies=[Depends(get_current_user)]` on the whole router. Put a new route in the folder that matches its auth requirement. Role checks (`AdminUser`, `SuperAdminUser`) and the first-login gate (`ActiveUser`) are added per route on top of that.
- `dependencies.py` (repo root) holds the shared FastAPI dependencies: `DbSession`, `CurrentUser` (valid access token, active account), `ActiveUser` (also blocks while a password change is pending), and `AdminUser`. Routers import these from `dependencies`. Auth uses a plain `HTTPBearer` scheme, so `/docs` Authorize takes an access token from either login endpoint.
- First-login rule: accounts created by an admin have `doit_changer_mot_de_passe = True`. Such a user gets a token, but every route that uses `ActiveUser` or `AdminUser` returns 403 until `POST /compte/changer-mot-de-passe` succeeds. Self-registered adherents don't have the flag.
- Layering: routers → `dependencies.py` → `src/services/` (business rules: duplicate emails, password checks, temporary passwords) → `src/models/` (ORM) and `src/schemas/` (Pydantic). Routers should stay thin and call services. `services/utilisateur.py` raises plain exceptions (`EmailDejaUtilise`, `IdentifiantsInvalides`, `CompteDesactive`, `MotDePasseActuelIncorrect`) that routers map to HTTP status codes.
- Tokens: access tokens (15 min) authorize requests; refresh tokens (7 days) are only accepted by `/auth/refresh` and `/auth/logout`. Both are JWTs (HS256, `SECRET_KEY`) with a `type` claim, and `decode_token(token, expected_type)` enforces it, so one can't stand in for the other. Refresh tokens are rotated on every use; each row in `jeton_rafraichissement` stores only the SHA-256 hash. Reusing a revoked refresh token revokes all of that user's sessions. Don't store raw refresh tokens.
- Passwords are hashed with `bcrypt` directly in `src/core/security.py`. bcrypt only uses 72 bytes, so schemas reject longer passwords instead of truncating.
- `src/schemas/` holds Pydantic v2 request/response models, one module per domain group. `*Create`/`*Update` models are plain `BaseModel`; `*Read` models subclass `ReadSchema` (`from_attributes=True`). Enum values are duplicated as `Literal` types in `schemas/common.py` to keep schemas free of SQLAlchemy imports; keep them in sync with `src/models`. Responses must never expose `mot_de_passe_hash`.
- `src/db/__init__.py` builds the engine and `SessionLocal` from `settings.DATABASE_URL` and defines the declarative `Base` and `get_db()`. Models import `Base` from here.
- `src/models/` is the domain schema, written for MySQL, one model per file. `__init__.py` re-exports all of them. `enums.py` holds the enums and the `str_enum` helper; `livre_auteur.py` is the many-to-many table. Cross-model references are string-based, so model files don't import each other.
  - Enums are stored as VARCHAR with CHECK constraints via `str_enum`, not native MySQL ENUMs.
  - Two "at most one active" rules use a `Computed` persisted column plus a unique index, because MySQL has no partial indexes: one active cart per user (`Panier.actif_utilisateur`) and one active loan per copy (`Emprunt.exemplaire_actif`). Keep these when editing those models.
  - Column and table names are French; keep to that convention.
- Migrations: `alembic/versions/` holds the revisions, in order: `6998252a488d_initial_schema.py`, then `19513afb0f60_add_refresh_tokens.py`. They were generated against SQLite, so they're dialect-neutral; MySQL SQL can be previewed with `--sql`. Don't edit an applied revision; add a new one.
- `src/core/config.py` defines `Settings` and the `settings` singleton. Add new config as fields on `Settings` and the matching key to both `.env.dev` and `.env.production`.
- Only the user/auth domain has services, routes, and schemas. Catalogue, cart, order, and loan endpoints don't exist yet.

## Known state

- The local database server is MariaDB 10.4 (not MySQL). Migrations use syntax that works on both; `DROP CONSTRAINT` is used instead of `DROP CHECK`.
- `.env.dev` sets `MYSQL_USER=root` with no password, on `localhost` (`DATABASE_URL` is derived from it). The `biblio` database exists and is at revision `d63af98486b5` (head): 16 tables including `alembic_version`.
- Only the user/auth domain has services, routes, and schemas. Catalogue, cart, order, and loan endpoints don't exist yet.
- Dependencies were added with `uv add` (SQLAlchemy, PyMySQL, Alembic, PyJWT, bcrypt, pydantic-settings, python-dotenv, email-validator). `requirements.txt` may still need regenerating with `uv export`.
