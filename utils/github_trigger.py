import requests
import json
import os
import streamlit as st

def trigger_github_action(task_id: str, task_name: str) -> bool:
    """
    Triggers the GitHub Action via repository_dispatch.
    Returns True if successful, False otherwise.
    """
    try:
        # Get GitHub configuration from secrets/env
        gh_token = st.secrets.get("GH_PAT") or os.environ.get("GH_PAT")
        gh_repo = st.secrets.get("GH_REPO") or os.environ.get("GH_REPO") # format: owner/repo

        if not gh_token or not gh_repo:
            st.error("Missing GitHub configuration (GH_PAT or GH_REPO). Task saved in DB but Action not started.")
            return False

        url = f"https://api.github.com/repos/{gh_repo}/dispatches"
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {gh_token}",
            "X-GitHub-Api-Version": "2022-11-28"
        }

        payload = {
            "event_type": "run_task",
            "client_payload": {
                "task_id": task_id,
                "task_name": task_name
            }
        }

        response = requests.post(url, headers=headers, json=payload)

        if response.status_code == 204:
            return True
        else:
            st.error(f"Failed to trigger action: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        st.error(f"Error triggering GitHub Action: {e}")
        return False
