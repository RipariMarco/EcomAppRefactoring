import streamlit as st
import traceback
import asyncio
import os
import time
import json
import zipfile
import io
from io import BytesIO
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
import dropbox as dbx_lib

from utils import *
from functions.gsheet import get_sheet, append_to_sheet
from functions.dropbox import get_dropbox_access_token, upload_to_dropbox
from functions.traduzioni import (
    download_translation_db_from_github,
    upload_translation_db_to_github,
    translate_column_parallel
)
from functions.descrizioni import (
    build_faiss_index, retrieve_similar, build_unified_prompt,
    generate_all_prompts, calcola_tokens, LANG_LABELS, LANG_NAMES
)

DESC_SHEET_ID = st.secrets.get("DESC_GSHEET_ID")

def append_logs(sheet_id, logs):
    sheet = get_sheet(sheet_id, "logs")
    if not logs:
        return
    rows = []
    for log in logs:
        rows.append([
            log.get("utente", ""),
            log.get("sku", ""),
            log.get("status", ""),
            log.get("prompt", ""),
            log.get("output", ""),
            log.get("timestamp", ""),
            log.get("prompt_tokens", 0),
            log.get("completion_tokens", 0),
            log.get("total_tokens", 0),
            log.get("estimated_cost_usd", 0)
        ])
    sheet.append_rows(rows)

def genera_descrizioni():
    st.header("📝 Genera Descrizioni Prodotto")
    st.markdown("Carica un CSV di prodotti per generare descrizioni SEO-oriented in più lingue.")
    
    uploaded = st.file_uploader("Carica un file CSV", type="csv", key="desc_csv_uploader")
    
    if uploaded:
        df_input = read_csv_auto_encoding(uploaded, ";")
        if "skucolore" in df_input.columns:
            df_input["skucolore"] = df_input["skucolore"].astype(str)
        st.session_state["df_input"] = df_input

        if "col_weights" not in st.session_state:
            st.session_state.col_weights = {}
        if "col_display_names" not in st.session_state:
            st.session_state.col_display_names = {}
        if "selected_cols" not in st.session_state:
            st.session_state.selected_cols = []
        if "config_ready" not in st.session_state:
            st.session_state.config_ready = False
        if "generate" not in st.session_state:
            st.session_state.generate = False
        st.success("✅ File caricato con successo!")

    if "df_input" in st.session_state:
        df_input = st.session_state.df_input
        st.subheader("🧾 Anteprima Dati")
        st.dataframe(df_input.head())

        with st.expander("⚙️ Configura Colonne e Prompt", expanded=True):
            available_cols = [col for col in df_input.columns if col not in ["Description", "Description2"]]

            def_column = ["SKU famille", "Saison", "Silouhette", "sole_material_zalando",
                          "shoe_fastener_zalando", "upper_material_zalando", "futter_zalando", "Sp.feature"]

            trans_def_colum = {"Saison": "Stagione", "Silouhette": "Tipo di calzatura",
                               "sole_material_zalando": "Soletta interna", "shoe_fastener_zalando": "Chiusura",
                               "upper_material_zalando": "Tomaia", "futter_zalando": "Fodera interna",
                               "Sp.feature": "Caratteristica", "SKU famille": "Codice Articolo"}

            def_col_weights = {"SKU famille": 5, "Saison": 4, "Silouhette": 4, "sole_material_zalando": 3,
                               "shoe_fastener_zalando": 1, "upper_material_zalando": 3, "futter_zalando": 3, "Sp.feature": 1}

            st.session_state.selected_cols = st.multiselect("Colonne da includere", options=available_cols, default=[c for c in def_column if c in df_input.columns])
    
            if st.session_state.selected_cols:
                if st.button("▶️ Configura Pesi ed Etichette"):
                    st.session_state.config_ready = True
    
            if st.session_state.get("config_ready"):
                for col in st.session_state.selected_cols:
                    st.session_state.col_weights.setdefault(col, def_col_weights.get(col, 1))
                    st.session_state.col_display_names.setdefault(col, trans_def_colum.get(col, col))
    
                    cols = st.columns([2, 3])
                    with cols[0]:
                        st.session_state.col_weights[col] = st.slider(f"Peso: {col}", 0, 5, st.session_state.col_weights[col], key=f"p_{col}")
                    with cols[1]:
                        st.session_state.col_display_names[col] = st.text_input(f"Etichetta: {col}", value=st.session_state.col_display_names[col], key=f"l_{col}")
    
        with st.expander("🌍 Lingue, Tono e Modello"):
            c1, c2, c3 = st.columns(3)
            with c1:
                marchio = st.radio("Marchio", ["NAT", "FAL", "FM JUNIOR", "WZ BIMBO", "VB", "FM", "WZ", "CC"])
                use_simili = st.checkbox("Usa RAG (descrizioni simili)", value=True)
                k_simili = 5 if use_simili else 0
                use_model = st.selectbox("Modello OpenAI", ["gpt-4o-mini", "gpt-4o", "gpt-5.4-mini", "gpt-3.5-turbo"], index=0)
            with c2:
                selected_labels = st.multiselect("Lingue", options=list(LANG_LABELS.keys()), default=["Italiano"])
                selected_langs = [LANG_LABELS[l] for l in selected_labels]
                #selected_tones = st.multiselect("Tono", ["informale", "conversazionale", "chiaro e diretto", "professionale", "amichevole", "accattivante", "descrittivo", "tecnico", "ironico", "minimal", "user friendly", "SEO-friendly", "SEO-optimized"], default=["informale", "conversazionale", "chiaro e diretto", "user friendly", "SEO-friendly", "SEO-optimized"])
                selected_tones = st.multiselect("Tono", ["descrittivo", "chiaro e diretto", "professionale", "amichevole", "accattivante", "minimal", "editoriale", "narrativo"], default=["descrittivo", "chiaro e diretto", "editoriale"])
            with c3:
                desc_lunga_length = st.select_slider("Parole (Lunga)", options=["20", "40", "60", "80", "100"], value="60")
                desc_breve_length = st.select_slider("Parole (Breve)", options=["10", "20", "30", "40", "50"], value="20")

        if st.button("💰 Stima Costi"):
            t, c, p = calcola_tokens(df_input, st.session_state.col_display_names, selected_langs, selected_tones, desc_lunga_length, desc_breve_length, k_simili, marchio, st.session_state.get("faiss_index"), DEBUG=True)
            st.info(f"Token stimati: ~{t} | Costo stimato: ${c:.6f}")

        if st.button("🚀 Avvia Generazione in Background"):
            from utils.db import create_task
            from utils.github_trigger import trigger_github_action

            # Prepara i dati di input per il task
            input_data = {
                "marchio": marchio,
                "selected_langs": selected_langs,
                "selected_tones": selected_tones,
                "desc_lunga_length": desc_lunga_length,
                "desc_breve_length": desc_breve_length,
                "k_simili": k_simili,
                "col_display_names": st.session_state.col_display_names,
                "col_weights": st.session_state.col_weights,
                "df_input_json": df_input.to_json(orient="records"), # Passiamo il df come JSON
                "use_model": use_model
            }

            # Crea il task su Supabase
            user_email = st.session_state.user.get("email")
            task_id = create_task(user_email, "genera_descrizioni", input_data)

            if task_id:
                # Triggera la GitHub Action
                if trigger_github_action(task_id, "genera_descrizioni"):
                    st.success("✅ Generazione avviata in background! Puoi chiudere questa pagina.")
                    st.info("Visualizza lo stato e scarica i file dalla pagina 'Le mie Operazioni'.")
                else:
                    st.error("Errore nell'avvio del task in background, ma il task è stato salvato nel database.")
            else:
                 st.error("Errore nella creazione del task su Supabase.")

            
