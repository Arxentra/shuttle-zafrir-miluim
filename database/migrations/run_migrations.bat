@echo off
REM Run database migrations for CSV fields
REM This script applies migrations to add CSV support to the database

echo Running database migrations...
echo.

REM Set database connection details
set PGPASSWORD=postgres123
set PGHOST=localhost
set PGPORT=5432
set PGDATABASE=tzafrir_shuttle
set PGUSER=postgres

echo Applying migration: add_csv_fields_to_shuttles.sql
psql -U %PGUSER% -d %PGDATABASE% -f add_csv_fields_to_shuttles.sql
if %ERRORLEVEL% NEQ 0 (
    echo Error applying migration: add_csv_fields_to_shuttles.sql
    pause
    exit /b 1
)

echo.
echo Applying migration: add_csv_fields_to_shuttle_schedules.sql
psql -U %PGUSER% -d %PGDATABASE% -f add_csv_fields_to_shuttle_schedules.sql
if %ERRORLEVEL% NEQ 0 (
    echo Error applying migration: add_csv_fields_to_shuttle_schedules.sql
    pause
    exit /b 1
)

echo.
echo All migrations applied successfully!
pause
