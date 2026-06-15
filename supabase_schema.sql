# supabase_schema.sql
-- This file contains the SQL script to setup the new tables for the app in Supabase.
-- It should be executed in the Supabase SQL Editor.

-- Drop existing tables if needed (use with caution!)
-- DROP TABLE IF EXISTS task_logs;
-- DROP TABLE IF EXISTS tasks;

-- 1. Create `tasks` table
CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_email TEXT NOT NULL,
    task_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'in_progress', 'completed', 'error'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    input_data JSONB, -- Store input parameters for the task
    output_data JSONB, -- Store outputs, like file URLs or summary text
    error_message TEXT -- Store error message if status is 'error'
);

-- 2. Create `task_logs` table (Optional, for detailed logging during execution)
CREATE TABLE IF NOT EXISTS task_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id UUID REFERENCES tasks(id) ON DELETE CASCADE,
    log_level TEXT NOT NULL DEFAULT 'INFO', -- 'INFO', 'WARNING', 'ERROR'
    message TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Note: We might also want RLS (Row Level Security) policies if users access Supabase directly from the browser,
-- but since we're using service_role_key in backend/actions, we can bypass RLS or set basic ones.

-- Enable RLS (Optional but good practice)
-- ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE task_logs ENABLE ROW LEVEL SECURITY;

-- Allow read access to all authenticated users for now
-- CREATE POLICY "Allow read access for all users" ON tasks FOR SELECT USING (true);
-- CREATE POLICY "Allow read access for all users" ON task_logs FOR SELECT USING (true);
