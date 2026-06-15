import streamlit as st
import pandas as pd
from utils.db import get_all_tasks, get_all_logs

def log_admin_view():
    st.title("🛡️ Admin: Monitoraggio Globale")
    st.markdown("Visualizza tutte le operazioni e i log di sistema di tutti gli utenti.")

    if st.session_state.user.get("role") != "admin":
        st.error("Accesso negato. Solo gli amministratori possono visualizzare questa pagina.")
        return

    tab1, tab2 = st.tabs(["Tutte le Operazioni", "Log di Sistema"])

    with tab1:
        st.subheader("Operazioni (Tasks)")
        if st.button("🔄 Aggiorna Tasks", key="refresh_all_tasks"):
            st.rerun()

        tasks = get_all_tasks()
        if tasks:
            task_data = []
            for t in tasks:
                task_data.append({
                    "Utente": t.get("user_email"),
                    "Operazione": t.get("task_name"),
                    "Stato": t.get("status"),
                    "ID": t.get("id"),
                    "Creata il": pd.to_datetime(t.get("created_at")).strftime("%Y-%m-%d %H:%M:%S")
                })

            df_tasks = pd.DataFrame(task_data)

            def color_status(val):
                color = 'black'
                if val == 'completed': color = 'green'
                elif val == 'error': color = 'red'
                elif val == 'in_progress': color = 'orange'
                elif val == 'pending': color = 'blue'
                return f'color: {color}; font-weight: bold'

            st.dataframe(
                df_tasks.style.map(color_status, subset=['Stato']),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Nessuna operazione registrata nel sistema.")

    with tab2:
        st.subheader("Log Centralizzati")
        if st.button("🔄 Aggiorna Log", key="refresh_all_logs"):
            st.rerun()

        logs = get_all_logs(limit=500)
        if logs:
            log_data = []
            for l in logs:
                task_info = l.get("tasks", {}) or {}
                log_data.append({
                    "Livello": l.get("log_level"),
                    "Utente": task_info.get("user_email", "Sconosciuto"),
                    "Task": task_info.get("task_name", "Sconosciuto"),
                    "Messaggio": l.get("message"),
                    "Data": pd.to_datetime(l.get("created_at")).strftime("%Y-%m-%d %H:%M:%S")
                })

            df_logs = pd.DataFrame(log_data)

            # Filters
            col1, col2 = st.columns(2)
            with col1:
                filter_level = st.multiselect("Filtra per Livello", ["INFO", "WARNING", "ERROR"], default=["INFO", "WARNING", "ERROR"])
            with col2:
                users = df_logs["Utente"].unique().tolist()
                filter_user = st.multiselect("Filtra per Utente", users, default=users)

            filtered_df = df_logs[(df_logs["Livello"].isin(filter_level)) & (df_logs["Utente"].isin(filter_user))]

            def color_level(val):
                color = 'black'
                if val == 'INFO': color = 'blue'
                elif val == 'WARNING': color = 'orange'
                elif val == 'ERROR': color = 'red'
                return f'color: {color}; font-weight: bold'

            st.dataframe(
                filtered_df.style.map(color_level, subset=['Livello']),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Nessun log presente nel sistema.")
