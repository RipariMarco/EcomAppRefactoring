from supabase import create_client, Client
import os
import json
from datetime import datetime

# In production (Streamlit Cloud), we use st.secrets.
# In local or GitHub Actions, we might use environment variables.

def get_supabase_client(admin=False):
    try:
        import streamlit as st
        supabase_url = st.secrets["SUPABASE_URL"]

        if admin:
            # Use service role key for admin operations (like modifying tasks from background jobs)
            key = st.secrets["SUPABASE_SERVICE_ROLE_KEY"]
        else:
            # Use anon key for standard operations
            key = st.secrets["SUPABASE_KEY"]

        return create_client(supabase_url, key)
    except Exception as e:
        # Fallback to environment variables if st.secrets is not available (e.g., in GitHub Actions)
        supabase_url = os.environ.get("SUPABASE_URL")
        if admin:
            key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        else:
            key = os.environ.get("SUPABASE_KEY", os.environ.get("SUPABASE_SERVICE_ROLE_KEY"))

        if supabase_url and key:
             return create_client(supabase_url, key)
        raise Exception("Supabase credentials not found in secrets or environment variables.")

# Task Management Functions

def create_task(user_email: str, task_name: str, input_data: dict = None) -> str:
    """Creates a new task in Supabase and returns its ID."""
    supabase = get_supabase_client(admin=True) # Use admin client to bypass RLS if not strictly configured

    task_data = {
        "user_email": user_email,
        "task_name": task_name,
        "status": "pending",
        "input_data": input_data or {}
    }

    response = supabase.table("tasks").insert(task_data).execute()
    if response.data:
        return response.data[0]["id"]
    return None

def update_task_status(task_id: str, status: str, output_data: dict = None, error_message: str = None):
    """Updates the status and optional data of a task."""
    supabase = get_supabase_client(admin=True)

    update_data = {
        "status": status,
        "updated_at": datetime.now().isoformat()
    }
    if output_data is not None:
        update_data["output_data"] = output_data
    if error_message is not None:
        update_data["error_message"] = error_message

    supabase.table("tasks").update(update_data).eq("id", task_id).execute()

def get_tasks_by_user(user_email: str):
    """Retrieves all tasks for a specific user, ordered by creation date."""
    supabase = get_supabase_client()
    response = supabase.table("tasks").select("*").eq("user_email", user_email).order("created_at", desc=True).execute()
    return response.data

def get_all_tasks():
    """Retrieves all tasks (for admin view)."""
    supabase = get_supabase_client(admin=True)
    response = supabase.table("tasks").select("*").order("created_at", desc=True).execute()
    return response.data

def get_task_by_id(task_id: str):
    supabase = get_supabase_client()
    response = supabase.table("tasks").select("*").eq("id", task_id).single().execute()
    return response.data

# Logging Functions

def log_task_message(task_id: str, message: str, level: str = "INFO"):
    """Logs a message related to a specific task."""
    supabase = get_supabase_client(admin=True)
    log_data = {
        "task_id": task_id,
        "message": message,
        "log_level": level
    }
    supabase.table("task_logs").insert(log_data).execute()

def get_task_logs(task_id: str):
    """Retrieves all logs for a specific task."""
    supabase = get_supabase_client(admin=True)
    response = supabase.table("task_logs").select("*").eq("task_id", task_id).order("created_at", asc=True).execute()
    return response.data

def get_all_logs(limit=1000):
     supabase = get_supabase_client(admin=True)
     response = supabase.table("task_logs").select("*, tasks(task_name, user_email)").order("created_at", desc=True).limit(limit).execute()
     return response.data
