# Apply the Alembic migrations to the MySQL database set in the env file for the chosen environment.
#   dev        -> .env.dev         (default)
#   production -> .env.production
#
# Before running:
#   1. Create the database (once):  mysql -u root -p < scripts\setup_database.sql
#   2. Make sure the env file for the target environment has the right MYSQL_* values
#      (user, password, host, database "biblio"). For production, the values come from
#      the platform's environment variables and .env.production is only a local copy.
#
# Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File scripts\migrate.ps1                       # dev
#   powershell -ExecutionPolicy Bypass -File scripts\migrate.ps1 -AppEnv production    # production
#
# Optional: also create the first super_admin after the migration:
#   powershell -ExecutionPolicy Bypass -File scripts\migrate.ps1 -SuperAdminEmail root@example.ma -SuperAdminNom Nom -SuperAdminPrenom Prenom

param(
    [ValidateSet("dev", "production")]
    [string]$AppEnv = "dev",
    [string]$SuperAdminEmail,
    [string]$SuperAdminNom,
    [string]$SuperAdminPrenom
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

# src/core/config.py reads APP_ENV from the process environment to pick .env.<APP_ENV>.
$env:APP_ENV = $AppEnv
Write-Host "Environment: $AppEnv (env file: .env.$AppEnv)"

Write-Host "[1/4] Checking the database connection..."
uv run python -c "import sys; sys.path.insert(0, '.'); from src.core.config import settings; from sqlalchemy import create_engine, text; e = create_engine(settings.DATABASE_URL); c = e.connect(); print('Connected to database:', c.execute(text('select database()')).scalar()); c.close()"
if ($LASTEXITCODE -ne 0) {
    throw "Cannot connect to MySQL. Check the MYSQL_* values for '$AppEnv' (.env.$AppEnv), the user's password, and that the database exists (scripts\setup_database.sql)."
}

Write-Host "[2/4] Revision before migration:"
cmd /c "uv run alembic current 2>&1"
if ($LASTEXITCODE -ne 0) { throw "alembic current failed." }

Write-Host "[3/4] Applying migrations (alembic upgrade head)..."
cmd /c "uv run alembic upgrade head 2>&1"
if ($LASTEXITCODE -ne 0) {
    throw "Migration failed. If the error says a table already exists, the database was built by hand and needs to be aligned with Alembic first (see CLAUDE.md)."
}

Write-Host "[4/4] Revision after migration:"
cmd /c "uv run alembic current 2>&1"
if ($LASTEXITCODE -ne 0) { throw "alembic current failed." }

if ($SuperAdminEmail) {
    if (-not ($SuperAdminNom -and $SuperAdminPrenom)) {
        throw "-SuperAdminNom and -SuperAdminPrenom are required with -SuperAdminEmail."
    }
    Write-Host "Creating the first super_admin..."
    uv run python -m scripts.create_super_admin --email $SuperAdminEmail --nom $SuperAdminNom --prenom $SuperAdminPrenom
    if ($LASTEXITCODE -ne 0) { throw "Creating the super_admin failed." }
}

Write-Host "Done."
