# -*- coding: utf-8 -*-
"""
POINT D'ENTRÉE PRINCIPAL STREAMLIT (Prêt pour GitHub + Streamlit Cloud + Supabase)
Plateforme indépendante d'Audit de Positionnement Marché, Écosystème & Impact IA.
Couvre toutes vos missions (CDC, Fonds privés, M&A, Banques, Collectivités, DLA)
avec routage intelligent PME vs Structures Atypiques de l'ESS.
"""

import os
import streamlit as st
import pandas as pd

from core.referentiels import REFERENTIELS_PME, REFERENTIELS_ESS
from core.supabase_repo import (
    est_connecte_supabase,
    lister_missions,
    creer_mission,
    supprimer_mission,
    charger_assessment,
)
from modules.vue_pme import afficher_audit_pme
from modules.vue_ess import afficher_audit_ess
from modules.vue_entretien import afficher_grille_entretien

st.set_page_config(
    page_title="Market & AI Due Diligence — Cabinet",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


def verifier_acces_cabinet() -> bool:
    pwd_secret = None
    try:
        pwd_secret = st.secrets.get("APP_PASSWORD")
    except Exception:
        pwd_secret = os.environ.get("APP_PASSWORD")
    if not pwd_secret:
        return True
    if st.session_state.get("_auth_ok"):
        return True
    st.title("🔒 Accès Cabinet — Plateforme Market & AI Due Diligence")
    saisie = st.text_input("Mot de passe cabinet", type="password")
    if st.button("Se connecter") and saisie == pwd_secret:
        st.session_state._auth_ok = True
        st.rerun()
    return False


if not verifier_acces_cabinet():
    st.stop()

missions = lister_missions()

with st.sidebar:
    st.title("🧭 Market & AI Audit")
    if est_connecte_supabase():
        st.success("🟢 Connecté à Supabase Cloud")
    else:
        st.warning("🟠 Mode Démo Local (ajoutez SUPABASE_URL & SUPABASE_KEY dans st.secrets)")

    mode_vue = st.radio(
        "Navigation",
        [
            "🗂️ Portefeuille & Benchmark Missions",
            "🔍 Audit Marché & IA (Dossier actif)",
            "🎙️ Questionnaire Dirigeant (Dossier actif)",
        ]
    )

    st.divider()
    st.subheader("Dossier actif")
    if missions:
        labels_m = [f"[{m['typologie_cible']}] {m['nom_cible']}" for m in missions]
        idx_sel = st.selectbox("Sélectionner une mission", range(len(missions)), format_func=lambda i: labels_m[i])
        mission_active = missions[idx_sel]
    else:
        mission_active = None
        st.info("Créez votre première mission ci-dessous.")

    with st.expander("➕ Nouvelle mission d'audit"):
        n_nom = st.text_input("Nom de la structure cible")
        n_type = st.radio("Architecture d'audit", ["PME", "ESS"], horizontal=True, help="PME = Sociétés classiques / SEM / ETI. ESS = Associations, SCIC, SCOP, SIAE, EA, structures atypiques.")
        n_siren = st.text_input("SIREN ou n° RNA (optionnel)")
        n_cp = st.text_input("Code postal", value="35000")
        n_naf = st.text_input("Code NAF (si PME)", value="62.02A")
        refs_dispo = list(REFERENTIELS_PME.keys()) if n_type == "PME" else list(REFERENTIELS_ESS.keys())
        n_ref = st.selectbox("Type de donneur d'ordre / mission", refs_dispo)
        n_mnt = st.number_input("Montant de l'opération (k€)", min_value=0.0, value=500.0, step=50.0)
        if st.button("Créer la mission", type="primary", use_container_width=True) and n_nom.strip():
            creer_mission({
                "nom_cible": n_nom.strip(),
                "typologie_cible": n_type,
                "siren_ou_rna": n_siren.strip(),
                "code_postal": n_cp.strip(),
                "code_naf": n_naf.strip(),
                "referentiel_mission": n_ref,
                "montant_operation_ke": n_mnt,
            })
            st.rerun()

if mode_vue == "🗂️ Portefeuille & Benchmark Missions":
    st.title("🗂️ Portefeuille des Missions d'Audit Marché & Impact IA")
    st.caption("Vue consolidée multi-donneurs d'ordre (CDC, Capital-Investissement, Banques, M&A, DLA, Collectivités) et passerelles vers vos outils Finance & RH.")

    if not missions:
        st.info("Aucune mission enregistrée.")
    else:
        recap = []
        for m in missions:
            ass = charger_assessment(m["id"])
            recap.append({
                "ID": m["id"],
                "Cible": m["nom_cible"],
                "Modèle": m["typologie_cible"],
                "Cadre Mission": m["referentiel_mission"],
                "CP": m.get("code_postal", ""),
                "Opération (k€)": m.get("montant_operation_ke", 0),
                "Score Ajusté (/100)": ass.get("score_ajuste", "Non évalué"),
                "Red Flags": ass.get("nb_red_flags", "-"),
                "Avis": ass.get("avis_recommande", "En attente"),
                "Pont Finance (Haircut / Coût caché)": ass.get("haircut_ca_pct", "-"),
                "Stress Prix IA (%)": ass.get("stress_prix_ia_pct", "-"),
            })
        df_port = pd.DataFrame(recap)
        st.dataframe(df_port.drop(columns=["ID"]), use_container_width=True)

        with st.expander("🗑️ Supprimer une mission du portefeuille"):
            del_m = st.selectbox("Choisir le dossier à supprimer", [""] + [f"{r['Cible']} ({r['ID']})" for r in recap])
            if st.button("Confirmer la suppression définitive") and del_m:
                mid = del_m.split("(")[-1].rstrip(")")
                supprimer_mission(mid)
                st.rerun()

elif mode_vue == "🔍 Audit Marché & IA (Dossier actif)":
    if not mission_active:
        st.warning("Veuillez créer ou sélectionner une mission dans la barre latérale.")
    elif mission_active["typologie_cible"] == "PME":
        afficher_audit_pme(mission_active)
    else:
        afficher_audit_ess(mission_active)

elif mode_vue == "🎙️ Questionnaire Dirigeant (Dossier actif)":
    if not mission_active:
        st.warning("Veuillez créer ou sélectionner une mission dans la barre latérale.")
    else:
        afficher_grille_entretien(mission_active)
