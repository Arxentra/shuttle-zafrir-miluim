-- Migration: Add CSV tracking fields to shuttles table
-- Date: 2025-10-08

-- Add CSV-related columns to shuttles table
ALTER TABLE shuttles
ADD COLUMN IF NOT EXISTS csv_file_path VARCHAR(500),
ADD COLUMN IF NOT EXISTS csv_uploaded_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS csv_status VARCHAR(50) DEFAULT 'none';

-- Update existing records to have 'none' as csv_status
UPDATE shuttles SET csv_status = 'none' WHERE csv_status IS NULL;

-- Add comment to table
COMMENT ON COLUMN shuttles.csv_file_path IS 'Path to the uploaded CSV file for this shuttle';
COMMENT ON COLUMN shuttles.csv_uploaded_at IS 'Timestamp when the CSV file was last uploaded';
COMMENT ON COLUMN shuttles.csv_status IS 'Status of CSV processing: none, uploaded, processing, success, error';
