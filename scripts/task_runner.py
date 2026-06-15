import os
import sys
import traceback
# We need to ensure the root directory is in path before importing utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.db import update_task_status, get_task_by_id, log_task_message

# Import your task implementations here
# For example:
# from functions.descrizioni import genera_descrizioni_background
# from functions.giacenze import import_giacenze_background

def run_task():
    task_id = os.environ.get("TASK_ID")
    task_name = os.environ.get("TASK_NAME")

    if not task_id or not task_name:
        print("Error: TASK_ID or TASK_NAME not provided in environment variables.")
        return

    try:
        # Mark task as in progress
        update_task_status(task_id, status="in_progress")
        log_task_message(task_id, f"Task '{task_name}' started.")

        task_data = get_task_by_id(task_id)
        input_data = task_data.get("input_data", {})

        output_data = {}

        # Route to specific task execution
        if task_name == "genera_descrizioni":
            # Example: output_data = genera_descrizioni_background(input_data, task_id)
            log_task_message(task_id, "Simulating descrizioni generation...")
            output_data = {"message": "Descrizioni generate con successo (simulato)"}

        elif task_name == "importa_giacenze":
            # Example: output_data = import_giacenze_background(input_data, task_id)
            log_task_message(task_id, "Simulating giacenze import...")
            output_data = {"message": "Giacenze importate (simulato)"}

        elif task_name == "genera_traduzioni":
            log_task_message(task_id, "Simulating traduzioni generation...")
            output_data = {"message": "Traduzioni generate con successo (simulato)"}

        else:
            raise ValueError(f"Unknown task_name: {task_name}")

        # Mark task as completed
        update_task_status(task_id, status="completed", output_data=output_data)
        log_task_message(task_id, f"Task '{task_name}' completed successfully.")

    except Exception as e:
        error_msg = str(e)
        trace = traceback.format_exc()
        print(f"Task Failed: {error_msg}\n{trace}")

        # Update status to error
        update_task_status(task_id, status="error", error_message=error_msg)
        log_task_message(task_id, f"Task Error: {error_msg}", level="ERROR")
        log_task_message(task_id, f"Traceback: {trace}", level="ERROR")

if __name__ == "__main__":
    run_task()
