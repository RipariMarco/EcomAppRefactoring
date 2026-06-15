import streamlit as st
import pandas as pd
from utils import get_tasks_by_user, get_task_logs

def dashboard_operazioni():
    st.title("📊 Dashboard Operazioni")
    st.markdown("Qui puoi monitorare lo stato delle tue operazioni in background.")

    if st.button("🔄 Aggiorna", key="refresh_tasks"):
        st.rerun()

    user_email = st.session_state.user.get("email")
    if not user_email:
        st.error("Errore: Email utente non trovata in sessione.")
        return

    tasks = get_tasks_by_user(user_email)

    if not tasks:
        st.info("Non hai ancora eseguito nessuna operazione.")
        return

    # Prepare data for display
    task_data = []
    for task in tasks:
        task_data.append({
            "ID": task["id"],
            "Operazione": task["task_name"],
            "Stato": task["status"],
            "Creata il": pd.to_datetime(task["created_at"]).strftime("%Y-%m-%d %H:%M:%S"),
            "Aggiornata il": pd.to_datetime(task["updated_at"]).strftime("%Y-%m-%d %H:%M:%S")
        })

    df = pd.DataFrame(task_data)

    # Custom styling for status column
    def color_status(val):
        color = 'black'
        if val == 'completed': color = 'green'
        elif val == 'error': color = 'red'
        elif val == 'in_progress': color = 'orange'
        elif val == 'pending': color = 'blue'
        return f'color: {color}; font-weight: bold'

    st.dataframe(
        df.style.map(color_status, subset=['Stato']),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Detailed view
    st.subheader("Dettaglio Operazione")
    selected_task_id = st.selectbox("Seleziona l'ID dell'operazione per vedere i dettagli:", df["ID"].tolist())

    if selected_task_id:
        # Find task
        task = next((t for t in tasks if t["id"] == selected_task_id), None)

        if task:
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Operazione:** {task['task_name']}")
                st.write(f"**Stato:** {task['status']}")
            with col2:
                 st.write(f"**Creato:** {pd.to_datetime(task['created_at']).strftime('%Y-%m-%d %H:%M:%S')}")

            # Show outputs if available
            if task.get("output_data"):
                st.write("**Risultati:**")
                st.json(task["output_data"])

            # Show error if available
            if task.get("error_message"):
                st.error(f"**Errore:** {task['error_message']}")

            # Show logs
            with st.expander("Log di esecuzione"):
                logs = get_task_logs(selected_task_id)
                if logs:
                    for log in logs:
                        icon = "ℹ️"
                        if log["log_level"] == "ERROR": icon = "❌"
                        elif log["log_level"] == "WARNING": icon = "⚠️"

                        time_str = pd.to_datetime(log["created_at"]).strftime("%H:%M:%S")
                        st.text(f"[{time_str}] {icon} {log['message']}")
                else:
                    st.write("Nessun log disponibile.")
