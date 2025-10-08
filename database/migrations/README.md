# Database Migrations for Admin Panel

This directory contains SQL migration files to add admin panel support to the database.

## Migrations Overview

Three migrations need to be applied:

1. **add_fields_to_companies.sql** - Adds `shuttle_number` and `is_active` to companies table
2. **add_csv_fields_to_shuttles.sql** - Adds CSV tracking fields to shuttles table
3. **add_csv_fields_to_shuttle_schedules.sql** - Adds CSV data fields to shuttle_schedules table

## How to Run Migrations

### Option 1: Using Python Script (Recommended)

```bash
cd database/migrations
python run_migrations.py
```

To check database status without applying migrations:
```bash
python run_migrations.py --check
```

### Option 2: Using PostgreSQL Command Line

If you have `psql` installed:

```bash
cd database/migrations
psql -U <username> -d <database_name> -f add_fields_to_companies.sql
psql -U <username> -d <database_name> -f add_csv_fields_to_shuttles.sql
psql -U <username> -d <database_name> -f add_csv_fields_to_shuttle_schedules.sql
```

### Option 3: Manual SQL Execution

Connect to your PostgreSQL database and run each SQL file manually:

1. Connect to your database using your preferred tool (pgAdmin, DBeaver, etc.)
2. Open and execute each SQL file in order:
   - `add_fields_to_companies.sql`
   - `add_csv_fields_to_shuttles.sql`
   - `add_csv_fields_to_shuttle_schedules.sql`

## What Gets Changed

### Companies Table
- Adds `shuttle_number` (INTEGER, nullable)
- Adds `is_active` (BOOLEAN, default true)

### Shuttles Table
- Adds `csv_file_path` (VARCHAR(500), nullable)
- Adds `csv_uploaded_at` (TIMESTAMP, nullable)
- Adds `csv_status` (VARCHAR(50), default 'none')

### Shuttle_Schedules Table
- Adds `time_slot` (VARCHAR(50), nullable)
- Adds `route_description` (VARCHAR(500), nullable)
- Adds `sort_order` (INTEGER, default 0)
- Adds `is_break` (BOOLEAN, default false)
- Makes `route_type`, `direction`, `departure_time` nullable

## Rollback (If Needed)

If you need to rollback these changes:

```sql
-- Rollback companies
ALTER TABLE companies
DROP COLUMN IF EXISTS shuttle_number,
DROP COLUMN IF EXISTS is_active;

-- Rollback shuttles
ALTER TABLE shuttles
DROP COLUMN IF EXISTS csv_file_path,
DROP COLUMN IF EXISTS csv_uploaded_at,
DROP COLUMN IF EXISTS csv_status;

-- Rollback shuttle_schedules
ALTER TABLE shuttle_schedules
DROP COLUMN IF EXISTS time_slot,
DROP COLUMN IF EXISTS route_description,
DROP COLUMN IF EXISTS sort_order,
DROP COLUMN IF EXISTS is_break;

ALTER TABLE shuttle_schedules
ALTER COLUMN route_type SET NOT NULL,
ALTER COLUMN direction SET NOT NULL,
ALTER COLUMN departure_time SET NOT NULL;
```

## Verification

After running migrations, verify the changes:

```sql
-- Check companies table
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'companies'
ORDER BY ordinal_position;

-- Check shuttles table
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'shuttles'
ORDER BY ordinal_position;

-- Check shuttle_schedules table
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'shuttle_schedules'
ORDER BY ordinal_position;
```

## Notes

- These migrations are safe to run multiple times (uses `IF NOT EXISTS` and `IF EXISTS`)
- All changes are additive - no data will be lost
- Existing functionality will continue to work
- The admin panel requires these migrations to function properly
