-- Migration: Add CSV-related fields to shuttle_schedules table
-- Date: 2025-10-08

-- Add CSV-related columns to shuttle_schedules table
ALTER TABLE shuttle_schedules
ADD COLUMN IF NOT EXISTS time_slot VARCHAR(50),
ADD COLUMN IF NOT EXISTS route_description VARCHAR(500),
ADD COLUMN IF NOT EXISTS sort_order INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS is_break BOOLEAN DEFAULT false;

-- Make route_type and direction nullable for CSV-based schedules
ALTER TABLE shuttle_schedules
ALTER COLUMN route_type DROP NOT NULL,
ALTER COLUMN direction DROP NOT NULL,
ALTER COLUMN departure_time DROP NOT NULL;

-- Update existing records
UPDATE shuttle_schedules SET sort_order = 0 WHERE sort_order IS NULL;
UPDATE shuttle_schedules SET is_break = false WHERE is_break IS NULL;

-- Add comments to columns
COMMENT ON COLUMN shuttle_schedules.time_slot IS 'Simple time string from CSV upload';
COMMENT ON COLUMN shuttle_schedules.route_description IS 'Route description from CSV upload';
COMMENT ON COLUMN shuttle_schedules.sort_order IS 'Display order for schedules';
COMMENT ON COLUMN shuttle_schedules.is_break IS 'Whether this schedule entry is a break';
