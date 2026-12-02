# -*- coding: utf-8 -*-
"""
Grille d'entretien contradictoire dirigeant persistée dans Supabase.
Utilisable en direct pendant le rendez-vous (PC ou tablette).
"""

import streamlit as st
from core.referentiels import QUESTIONS_ENTRETIEN
from core.supabase_repo import charger_entretien, sauvegarder_entretien

OPTIONS_CONVICTION = ["À approfondir", "Forte", "Moyenne", "Faible / Incohérence"]


def afficher_grille_entretien(mission: dict):
    audit_id = mission["id"]
    st.subheader(f"🎙️ Entretien Contradictoire Dirigeant — {mission['nom_cible']}")
    st.caption("Guide de questionnement Marché, Modèle Économique & Impact IA avec sauvegarde dans Supabase.")

    existant = charger_entretien(audit_id)
    reponses_courantes = {}

    for code, volet, q_open, q_crash, red_flag_oral in QUESTIONS_ENTRETIEN:
        init_val = existant.get(code, {"conviction": "À approfondir", "notes_auditeur": ""})
        idx_conv = OPTIONS_CONVICTION.index(init_val["conviction"]) if init_val["conviction"] in OPTIONS_CONVICTION else 0

        with st.expander(f"**{code} — {volet}** | Conviction : `{init_val['conviction']}`", expanded=(code in ("Q-01", "Q-06"))):
            st.markdown(f"**Question principale :** {q_open}")
            st.markdown(f"**Relance Crash-test :** *{q_crash}*")
            st.caption(f"🚩 **Signal d'alerte à l'oral :** {red_flag_oral}")
            c1, c2 = st.columns([1, 2.5])
            conv = c1.selectbox("Niveau de conviction", OPTIONS_CONVICTION, index=idx_conv, key=f"conv_{audit_id}_{code}")
            notes = c2.text_area("Notes d'entretien & points à vérifier en Data Room", value=init_val["notes_auditeur"], height=80, key=f"note_{audit_id}_{code}")
            reponses_courantes[code] = {"conviction": conv, "notes_auditeur": notes}

    nb_faibles = sum(1 for v in reponses_courantes.values() if v["conviction"] == "Faible / Incohérence")
    nb_fortes = sum(1 for v in reponses_courantes.values() if v["conviction"] == "Forte")
    m1, m2 = st.columns(2)
    m1.metric("Réponses jugées solides", f"{nb_fortes} / {len(QUESTIONS_ENTRETIEN)}")
    m2.metric("Incohérences détectées à l'oral", str(nb_faibles))

    if st.button("☁️ Enregistrer les notes d'entretien dans Supabase", type="primary"):
        if sauvegarder_entretien(audit_id, reponses_courantes):
            st.success("Notes d'entretien sauvegardées !")
