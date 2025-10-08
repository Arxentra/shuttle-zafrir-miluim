-- Migration: Add shuttle_number and is_active fields to companies table
-- Date: 2025-10-08

-- Add new columns to companies table
ALTER TABLE companies
ADD COLUMN IF NOT EXISTS shuttle_number INTEGER,
ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT true;

-- Update existing records to have is_active = true
UPDATE companies SET is_active = true WHERE is_active IS NULL;

-- Add comments to columns
COMMENT ON COLUMN companies.shuttle_number IS 'Shuttle number associated with this company';
COMMENT ON COLUMN companies.is_active IS 'Whether this company is active';
