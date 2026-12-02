# -*- coding: utf-8 -*-
"""
Module d'audit PME / ETI / SEM / Sociétés commerciales connecté à Supabase.
S'adapte au référentiel choisi (CDC, Capital-Investissement, Dette/Banque, Conseil).
"""

from datetime import date
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from core.referentiels import REFERENTIELS_PME
from core.open_data_et_calculs import (
    FIABILITE_SOURCE,
    calculer_poids_preuve,
    rechercher_entreprise_siren,
    scanner_ecosysteme_territorial,
    verifier_alertes_bodacc,
    obtenir_demographie_bassin,
    generer_classeur_excel_comite,
)
from core.supabase_repo import (
    charger_assessment,
    sauvegarder_assessment,
    lister_preuves,
    ajouter_preuve,
    supprimer_preuve,
    maj_metadonnees_mission,
)


def afficher_audit_pme(mission: dict):
    audit_id = mission["id"]
    saved = charger_assessment(audit_id)
    p = saved.get("payload_json", {}) if saved else {}

    st.subheader(f"🏢 Audit Positionnement Marché & IA (PME / Société) — {mission['nom_cible']}")

    ref_keys = list(REFERENTIELS_PME.keys())
    default_ref = mission.get("referentiel_mission") if mission.get("referentiel_mission") in ref_keys else ref_keys[0]
    col_r1, col_r2, col_r3 = st.columns([2.2, 1, 1])
    with col_r1:
        ref_choisi = st.selectbox("Référentiel de la mission (adapte pondérations & seuils)", ref_keys, index=ref_keys.index(default_ref))
    with col_r2:
        cp_cible = st.text_input("Code postal", value=mission.get("code_postal", "35000"), key=f"cp_{audit_id}")
    with col_r3:
        naf_cible = st.text_input("Code NAF", value=mission.get("code_naf", "62.02A"), key=f"naf_{audit_id}")

    ref_cfg = REFERENTIELS_PME[ref_choisi]
    poids_piliers = ref_cfg["poids"]
    st.caption(f"💡 **Doctrine appliquée :** {ref_cfg['description']}")

    if mission.get("siren_ou_rna"):
        res_s = rechercher_entreprise_siren(mission["siren_ou_rna"], limite=1)
        if res_s:
            e = res_s[0]
            alertes_b = verifier_alertes_bodacc(e["siren"])
            nb_crit = sum(1 for a in alertes_b if a["critique"] == "Oui")
            msg_b = f" | 🚨 **{nb_crit} alerte(s) BODACC procédure collective**" if nb_crit else " | ✅ Aucune procédure collective BODACC"
            st.info(f"**Fiche RNE/INSEE :** {e['nom']} ({e['commune']}) — NAF `{e['naf']}` — Dernier CA publié : `{e['ca_publie'] or 'Confidentiel'}`{msg_b}")

    t1, t2, t3, t4, t5 = st.tabs([
        "📡 1. Concurrents & Normes (Open Data / OPALE)",
        "⏳ 2. Data Room & Datation des Preuves",
        "🤖 3. Crash-Test Impact IA",
        "🎯 4. Notation des Piliers & Red Flags",
        "📊 5. Synthèse, Sauvegarde Cloud & Export"
    ])

    cache_conc_key = f"conc_{audit_id}"
    if cache_conc_key not in st.session_state:
        st.session_state[cache_conc_key] = pd.DataFrame(p.get("concurrents_snapshot", []))

    with t1:
        c1, c2, c3, c4 = st.columns([1.5, 1, 2, 1])
        f_naf = c1.text_input("Code NAF concurrents", value=naf_cible, key=f"fnaf_{audit_id}")
        f_dep = c2.text_input("Département (vide = France)", value=cp_cible[:2] if len(cp_cible) >= 2 else "", key=f"fdep_{audit_id}")
        sirens_man = c3.text_input("OU SIREN précis de concurrents (séparés par virgule)", value=p.get("sirens_manuels", ""), key=f"sman_{audit_id}")
        c4.write("")
        c4.write("")
        if c4.button("🔍 Scanner l'Open Data", key=f"btn_scan_{audit_id}", use_container_width=True):
            rows = []
            if sirens_man.strip():
                for s in sirens_man.split(","):
                    rows.extend(rechercher_entreprise_siren(s.strip(), limite=1))
            else:
                rows = scanner_ecosysteme_territorial(departement=f_dep, activite_principale=f_naf, limite=20)
            st.session_state[cache_conc_key] = pd.DataFrame(rows)

        bassin = obtenir_demographie_bassin(cp_cible)
        if bassin:
            st.caption(f"📍 Bassin {bassin.get('commune_principale')} : **{bassin.get('population_code_postal', 0):,} hab.** | EPCI ({bassin.get('epci')}) : **{bassin.get('population_epci', 0):,} hab.**")

        df_conc = st.session_state[cache_conc_key]
        if not df_conc.empty:
            cols_ok = [c for c in ["siren", "nom", "commune", "naf", "etp_estime", "dernier_exercice", "ca_publie", "resultat_net_publie", "tcac_historique_pct", "ca_par_etp_estime"] if c in df_conc.columns]
            st.dataframe(df_conc[cols_ok], use_container_width=True)

        st.divider()
        col_bp, col_op = st.columns(2)
        with col_bp:
            st.markdown("##### 🗣️ Hypothèses Business Plan (Déclaratif)")
            tcac_bp = st.number_input("Croissance annuelle moyenne CA prévue au BP (%/an)", value=float(p.get("tcac_bp", 18.0)), step=1.0)
            ebe_bp = st.number_input("Marge d'EBE / EBITDA cible au BP (% CA)", value=float(p.get("ebe_bp", 15.0)), step=0.5)
            ca_etp_bp = st.number_input("Productivité cible : CA / ETP (k€)", value=float(p.get("ca_etp_bp", 160.0)), step=5.0)
            part_c1 = st.slider("Poids du 1er client dans le CA (%)", 0, 100, int(p.get("part_c1", 25)))
            part_ferme = st.slider("Part du CA N+1 sécurisée par commandes fermes signées (%)", 0, 100, int(p.get("part_ferme", 55)))
        with col_op:
            st.markdown("##### 🏛️ Réalité du Secteur (OPALE BdF / Concurrents)")
            tcac_sec = st.number_input("Croissance médiane du secteur (%/an)", value=float(p.get("tcac_sec", 4.5)), step=0.5)
            ebe_sec = st.number_input("Médiane EBE / EBITDA sectorielle (% CA)", value=float(p.get("ebe_sec", 9.5)), step=0.5)
            ca_etp_sec = st.number_input("Productivité médiane secteur : CA / ETP (k€)", value=float(p.get("ca_etp_sec", 130.0)), step=5.0)
            nb_bodacc = st.number_input("Concurrents locaux en procédure collective (BODACC)", min_value=0, value=int(p.get("nb_bodacc", 0)), step=1)

        ecart_tcac = tcac_bp - tcac_sec
        ecart_ebe = ebe_bp - ebe_sec
        ecart_prod = (ca_etp_bp / max(1.0, ca_etp_sec) - 1.0) * 100
        m1, m2, m3 = st.columns(3)
        m1.metric("Spread Croissance BP vs Secteur", f"{ecart_tcac:+.1f} pts/an")
        m2.metric("Spread EBE vs Médiane OPALE", f"{ecart_ebe:+.1f} pts")
        m3.metric("Écart Productivité CA/ETP", f"{ecart_prod:+.1f} %")

    with t2:
        demi_vie = st.slider("Demi-vie de péremption d'une étude de marché (mois)", 12, 48, int(p.get("demi_vie", 24)))
        with st.expander("➕ Enregistrer une pièce justificative (et archiver le PDF dans Supabase Storage)"):
            ep1, ep2, ep3 = st.columns(3)
            pil_ev = ep1.selectbox("Pilier concerné", list(poids_piliers.keys()))
            nom_ev = ep2.text_input("Nom du document", placeholder="Ex: Rapport OPALE BdF / Contrats Top 5")
            dat_ev = ep3.date_input("Date de la donnée source", value=date.today())
            ep4, ep5 = st.columns(2)
            src_ev = ep4.selectbox("Niveau d'indépendance", list(FIABILITE_SOURCE.keys()))
            obs_ev = ep5.text_input("Constat auditeur")
            up_file = st.file_uploader("Joindre la pièce (PDF, XLSX, DOCX — stockée dans le bucket privé)", type=["pdf", "xlsx", "xls", "docx", "csv"])
            if st.button("💾 Ajouter la preuve au dossier", key=f"add_ev_{audit_id}") and nom_ev:
                calc = calculer_poids_preuve(dat_ev, src_ev, demi_vie_mois=float(demi_vie))
                f_bytes = up_file.getvalue() if up_file else None
                f_name = up_file.name if up_file else ""
                ajouter_preuve(
                    audit_id,
                    {
                        "pilier_ou_nature": pil_ev,
                        "intitule_piece": nom_ev,
                        "date_reference": dat_ev,
                        "type_source": src_ev,
                        "indice_probant": calc["poids_probant"],
                        "constat": obs_ev,
                    },
                    file_bytes=f_bytes,
                    filename=f_name,
                )
                st.rerun()

        raw_evs = lister_preuves(audit_id)
        rows_ev = []
        for ev in raw_evs:
            d_ref = date.fromisoformat(str(ev["date_reference"])[:10])
            c_ev = calculer_poids_preuve(d_ref, ev["type_source"], demi_vie_mois=float(demi_vie))
            rows_ev.append({
                "id": ev.get("id", ""),
                "Pilier": ev["pilier_ou_nature"],
                "Pièce": ev["intitule_piece"],
                "Date": d_ref.strftime("%d/%m/%Y"),
                "Âge (mois)": c_ev["age_mois"],
                "Source": ev["type_source"],
                "Indice Probant": c_ev["poids_probant"],
                "Fichier Cloud": "📎 Oui" if ev.get("storage_path") else "—",
                "Constat": ev.get("constat", ""),
            })
        df_ev = pd.DataFrame(rows_ev)
        if not df_ev.empty:
            st.dataframe(df_ev.drop(columns=["id"]), use_container_width=True)
            del_col1, del_col2 = st.columns([3, 1])
            ev_to_del = del_col1.selectbox("Supprimer une pièce", options=[""] + [f"{r['Pilier']} — {r['Pièce']} ({r['id']})" for r in rows_ev])
            if del_col2.button("🗑️ Supprimer") and ev_to_del:
                eid = ev_to_del.split("(")[-1].rstrip(")")
                supprimer_preuve(audit_id, eid)
                st.rerun()
        else:
            st.info("Aucune preuve enregistrée sur ce dossier pour le moment : les notes hautes (>3/5) subiront une décote de prudence tant qu'elles ne sont pas documentées.")

    with t3:
        ia1, ia2 = st.columns(2)
        with ia1:
            s_ia_sub = st.slider("1. Immunité face à la substitution IA (/5)", 1, 5, int(p.get("s_ia_sub", 4)))
            s_ia_prx = st.slider("2. Résilience du modèle de facturation (/5)", 1, 5, int(p.get("s_ia_prx", 4)))
            s_ia_prd = st.slider("3. Gains de productivité internes & ROI EBITDA (/5)", 1, 5, int(p.get("s_ia_prd", 3)))
        with ia2:
            s_ia_dat = st.slider("4. Patrimoine Data propriétaire & SI (/5)", 1, 5, int(p.get("s_ia_dat", 3)))
            s_ia_cnf = st.slider("5. Gouvernance, RGPD, AI Act & Souveraineté (/5)", 1, 5, int(p.get("s_ia_cnf", 3)))
            ca_regie = st.slider("Part du CA vendue au temps passé / jour-homme (%)", 0, 100, int(p.get("ca_regie", 20)))

        note_ia = round(0.35 * s_ia_sub + 0.25 * s_ia_prx + 0.20 * s_ia_prd + 0.10 * s_ia_dat + 0.10 * s_ia_cnf, 2)
        stress_ia = -round((ca_regie / 100.0) * (6 - s_ia_prx) * 5.0, 1)
        st.info(f"**Note Pilier IA :** `{note_ia:.2f} / 5` | **Stress-test tarifaire IA à injecter dans l'outil Financier :** `{stress_ia}%`")

    with t4:
        sc1, sc2 = st.columns(2)
        with sc1:
            n_m = st.slider("Pilier 1 — Profondeur & Dynamique du Marché (/5)", 1.0, 5.0, float(p.get("n_m", 3.8)), 0.2)
            n_c = st.slider("Pilier 2 — Intensité Concurrentielle & Barrières (/5)", 1.0, 5.0, float(p.get("n_c", 3.6)), 0.2)
            n_t = st.slider("Pilier 3 — Proposition de Valeur, Récurrence & Prix (/5)", 1.0, 5.0, float(p.get("n_t", 3.8)), 0.2)
        with sc2:
            n_s = st.slider(f"Pilier 4 — {ref_cfg['label_pilier4']} (/5)", 1.0, 5.0, float(p.get("n_s", 4.0)), 0.2)
            n_e = st.slider("Pilier 5 — Crédibilité Go-to-Market vs Moyens RH (/5)", 1.0, 5.0, float(p.get("n_e", 3.2)), 0.2)

        st.markdown("##### 🚨 Red Flags Bloquants")
        rf_loi = st.checkbox("Mirage du carnet de commandes (LOI non engageantes comptées en CA acquis)", value=bool(p.get("rf_loi", False)))
        rf_cli = st.checkbox("Dépendance mono-client > 45% sans contrat pluriannuel ferme", value=bool(p.get("rf_cli", part_c1 > 45)))
        rf_reg = st.checkbox("Risque réglementaire critique / Aide d'État / Survie sous perfusion", value=bool(p.get("rf_reg", False)))
        rf_iaw = st.checkbox("AI-Washing sur multiple de valorisation ou non-conformité AI Act Haut Risque", value=bool(p.get("rf_iaw", s_ia_cnf == 1)))
        nb_rf = sum([rf_loi, rf_cli, rf_reg, rf_iaw])

    with t5:
        notes_map = {
            "Marché": n_m, "Concurrence": n_c, "Traction": n_t,
            "Strategie_Impact": n_s, "Execution": n_e, "Impact_IA": note_ia
        }
        syn_rows = []
        sc_brut = 0.0
        sc_aj = 0.0
        for pil, w in poids_piliers.items():
            nb = notes_map[pil]
            if not df_ev.empty and pil in df_ev["Pilier"].values:
                fiab = float(df_ev[df_ev["Pilier"] == pil]["Indice Probant"].mean())
            else:
                fiab = 0.50
            malus = max(0.0, (nb - 3.0) * (0.65 - fiab) * 0.8) if fiab < 0.65 and nb > 3.0 else 0.0
            na = round(max(1.0, nb - malus), 2)
            sc_brut += (nb / 5.0) * w * 100
            sc_aj += (na / 5.0) * w * 100
            syn_rows.append({
                "Pilier": pil,
                "Pondération": f"{int(w * 100)}%",
                "Note Brute (/5)": nb,
                "Solidité Preuves": round(fiab, 2),
                "Note Ajustée (/5)": na,
                "Points (/100)": round((na / 5.0) * w * 100, 1),
            })

        pen_disso = (5.0 if (ecart_tcac > 12.0 and part_ferme < 50) else 0.0) + (3.0 if nb_bodacc >= 2 else 0.0)
        score_final = round(max(0.0, sc_aj - pen_disso), 1)
        sc_brut = round(sc_brut, 1)

        seuil_fav = ref_cfg["seuil_favorable"]
        if nb_rf > 0:
            avis = "🔴 NO-GO / BLOQUANT (Red Flag actif)"
        elif score_final >= seuil_fav:
            avis = "🟢 FAVORABLE (Positionnement robuste & documenté)"
        elif score_final >= 58.0:
            avis = "🟠 FAVORABLE SOUS CONDITIONS & DÉCOTE BP"
        else:
            avis = "🔴 DÉFAVORABLE (Risque marché / exécution excessif)"

        haircut = "0% à -5%" if score_final >= seuil_fav else ("-15% sur CA BP" if score_final >= 58.0 else "-25% à -35% sur CA BP")

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Score Brut (/100)", f"{sc_brut:.1f}")
        k2.metric("Score Ajusté Preuves & Réalité (/100)", f"{score_final:.1f}", delta=f"{score_final - sc_brut:+.1f} pts")
        k3.metric("Red Flags", str(nb_rf))
        k4.metric("Haircut CA (Pont Outil Finance)", haircut)
        st.subheader(f"Avis Recommandé : {avis}")

        df_syn = pd.DataFrame(syn_rows)
        cg, ct = st.columns([1, 1.2])
        with cg:
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(r=[r["Note Brute (/5)"] for r in syn_rows] + [syn_rows[0]["Note Brute (/5)"]], theta=[r["Pilier"] for r in syn_rows] + [syn_rows[0]["Pilier"]], fill="toself", name="Brut"))
            fig.add_trace(go.Scatterpolar(r=[r["Note Ajustée (/5)"] for r in syn_rows] + [syn_rows[0]["Note Ajustée (/5)"]], theta=[r["Pilier"] for r in syn_rows] + [syn_rows[0]["Pilier"]], fill="toself", name="Ajusté Preuves"))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 5])), height=350, margin=dict(t=25, b=25))
            st.plotly_chart(fig, use_container_width=True)
        with ct:
            st.dataframe(df_syn, use_container_width=True)

        recos = [
            f"Référentiel appliqué : {ref_choisi}.",
            f"Pont Outil Financier : appliquer une décote CA de {haircut} et un stress-test prix IA de {stress_ia}%.",
            f"Spread de croissance BP vs Secteur de {ecart_tcac:+.1f} pts/an ({100 - part_ferme}% du CA N+1 restant à signer).",
            "Pont Outil RH : croiser l'écart de productivité CA/ETP avec le plan de recrutement et de formation IA.",
        ]

        bsave, bexp = st.columns(2)
        if bsave.button("☁️ Sauvegarder l'audit dans Supabase", type="primary", use_container_width=True):
            maj_metadonnees_mission(audit_id, {"referentiel_mission": ref_choisi, "code_postal": cp_cible, "code_naf": naf_cible})
            ok = sauvegarder_assessment(audit_id, {
                "payload_json": {
                    "tcac_bp": tcac_bp, "ebe_bp": ebe_bp, "ca_etp_bp": ca_etp_bp,
                    "part_c1": part_c1, "part_ferme": part_ferme,
                    "tcac_sec": tcac_sec, "ebe_sec": ebe_sec, "ca_etp_sec": ca_etp_sec, "nb_bodacc": nb_bodacc,
                    "demi_vie": demi_vie, "sirens_manuels": sirens_man,
                    "s_ia_sub": s_ia_sub, "s_ia_prx": s_ia_prx, "s_ia_prd": s_ia_prd, "s_ia_dat": s_ia_dat, "s_ia_cnf": s_ia_cnf, "ca_regie": ca_regie,
                    "n_m": n_m, "n_c": n_c, "n_t": n_t, "n_s": n_s, "n_e": n_e,
                    "rf_loi": rf_loi, "rf_cli": rf_cli, "rf_reg": rf_reg, "rf_iaw": rf_iaw,
                    "concurrents_snapshot": df_conc.to_dict(orient="records") if not df_conc.empty else [],
                },
                "score_brut": sc_brut,
                "score_ajuste": score_final,
                "nb_red_flags": nb_rf,
                "avis_recommande": avis,
                "haircut_ca_pct": haircut,
                "stress_prix_ia_pct": stress_ia,
                "surcout_echelle_ess_ke": 0.0,
            })
            if ok:
                st.success("Audit enregistré avec succès dans Supabase !")

        xlsx_data = generer_classeur_excel_comite(
            titre_rapport=f"RAPPORT D'AUDIT MARCHÉ & IA — {mission['nom_cible']}",
            metadonnees={
                "Cible": mission["nom_cible"],
                "Référentiel Mission": ref_choisi,
                "Date": date.today().strftime("%d/%m/%Y"),
                "Montant Opération (k€)": mission.get("montant_operation_ke", 0),
                "Score Ajusté (/100)": score_final,
                "Avis": avis,
                "Haircut CA Financier": haircut,
            },
            df_synthese=df_syn,
            df_preuves=df_ev.drop(columns=["id"]) if not df_ev.empty else pd.DataFrame(),
            df_ecosysteme=df_conc,
            recommandations=recos,
        )
        bexp.download_button(
            "📥 Exporter le Rapport Excel (.xlsx)",
            data=xlsx_data,
            file_name=f"Audit_Marche_IA_{mission['nom_cible'].replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
