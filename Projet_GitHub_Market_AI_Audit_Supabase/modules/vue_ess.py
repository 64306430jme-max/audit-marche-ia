# -*- coding: utf-8 -*-
"""
Module d'audit Petites Structures Atypiques de l'ESS connecté à Supabase.
Fonctionne pour toute activité ESS et tout commanditaire (CDC/Banque des Territoires, DLA, Collectivités, Financeurs solidaires).
"""

from datetime import date, timedelta
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from core.referentiels import REFERENTIELS_ESS
from core.open_data_et_calculs import (
    FIABILITE_SOURCE,
    rechercher_entreprise_siren,
    scanner_ecosysteme_territorial,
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


def afficher_audit_ess(mission: dict):
    audit_id = mission["id"]
    saved = charger_assessment(audit_id)
    p = saved.get("payload_json", {}) if saved else {}

    st.subheader(f"🤝 Audit Besoin Territorial, Modèle Hybride & IA (ESS) — {mission['nom_cible']}")

    ref_keys = list(REFERENTIELS_ESS.keys())
    default_ref = mission.get("referentiel_mission") if mission.get("referentiel_mission") in ref_keys else ref_keys[0]
    cr1, cr2, cr3 = st.columns([2.2, 1, 1])
    with cr1:
        ref_choisi = st.selectbox("Cadre d'intervention de la mission", ref_keys, index=ref_keys.index(default_ref))
    with cr2:
        cp_ess = st.text_input("Code postal bassin", value=mission.get("code_postal", "35410"), key=f"cp_ess_{audit_id}")
    with cr3:
        budget_ke = st.number_input("Budget annuel total (k€)", min_value=15.0, value=float(p.get("budget_ke", 450.0)), step=15.0)

    ref_cfg = REFERENTIELS_ESS[ref_choisi]
    poids_ess = ref_cfg["poids"]
    st.caption(f"💡 **Orientation de l'audit :** {ref_cfg['description']}")

    if mission.get("siren_ou_rna"):
        res_e = rechercher_entreprise_siren(mission["siren_ou_rna"], limite=1)
        if res_e:
            e = res_e[0]
            st.info(f"**Fiche RNE / RNA :** {e['nom']} ({e['commune']}) — RNA `{e['id_rna'] or 'N/A'}` — ESS : `{e['est_ess']}` — SIAE : `{e['est_siae']}`")

    t1, t2, t3, t4, t5 = st.tabs([
        "🗺️ 1. Radar Bassin & Écosystème (Mots-clés)",
        "⚖️ 2. Crash-Test Hybridation & Coût Complet",
        "⏳ 3. Falaise des Conventions & Data Room",
        "🤖 4. Impact IA (Insertion / Terrain / Support)",
        "📊 5. Synthèse, Sauvegarde Cloud & Export"
    ])

    eco_key = f"eco_ess_{audit_id}"
    if eco_key not in st.session_state:
        st.session_state[eco_key] = pd.DataFrame(p.get("ecosysteme_snapshot", []))

    with t1:
        bassin = obtenir_demographie_bassin(cp_ess)
        if bassin:
            st.info(f"📍 **Bassin de vie ({bassin.get('commune_principale')})** — Population CP : **{bassin.get('population_code_postal', 0):,} hab.** | EPCI (*{bassin.get('epci')}*) : **{bassin.get('population_epci', 0):,} hab.**")

        ce1, ce2, ce3, ce4 = st.columns([2.2, 1, 1.3, 1])
        mots_cles = ce1.text_input("Mots-clés décrivant l'activité / objet social", value=p.get("mots_cles", "réemploi solidaire"), placeholder="Ex: mobilité rurale, habitat inclusif, tiers-lieu, maraîchage...")
        dep_scan = ce2.text_input("Département", value=cp_ess[:2] if len(cp_ess) >= 2 else "35")
        perim = ce3.selectbox("Filtre d'acteurs", ["Tout l'écosystème (ESS + Privé)", "Uniquement ESS", "Uniquement Associations RNA"])
        ce4.write("")
        ce4.write("")
        if ce4.button("🔎 Scanner le territoire", key=f"scan_ess_{audit_id}", use_container_width=True):
            rows = scanner_ecosysteme_territorial(
                mots_cles=mots_cles,
                departement=dep_scan,
                uniquement_ess=(perim == "Uniquement ESS"),
                inclure_associations=(perim == "Uniquement Associations RNA"),
                limite=25,
            )
            st.session_state[eco_key] = pd.DataFrame(rows)

        df_eco = st.session_state[eco_key]
        if not df_eco.empty:
            cols_e = [c for c in ["siren", "id_rna", "nom", "commune", "code_postal", "est_ess", "est_siae", "etp_estime", "date_creation"] if c in df_eco.columns]
            st.dataframe(df_eco[cols_e], use_container_width=True)

        s_besoin = st.slider("Intensité documentée du besoin local (/5)", 1, 5, int(p.get("s_besoin", 4)))
        s_coop = st.slider("Complémentarité & coopération avec l'écosystème local (/5)", 1, 5, int(p.get("s_coop", 4)))

    with t2:
        ch1, ch2 = st.columns(2)
        with ch1:
            ca_marchand = st.number_input("Recettes marchandes actuelles hors subventions (k€)", min_value=0.0, value=float(p.get("ca_marchand", 260.0)), step=10.0)
            ebe_compta = st.number_input("EBE comptable actuel (k€)", value=float(p.get("ebe_compta", 20.0)), step=5.0)
            mult_cible = st.slider("Facteur d'échelle visé à 3-5 ans (x activité)", 1.0, 4.0, float(p.get("mult_cible", 1.8)), 0.2)
        with ch2:
            locaux_gratuits = st.number_input("Valeur locative annuelle des locaux/matériels prêtés gratuitement (k€)", min_value=0.0, value=float(p.get("locaux_gratuits", 22.0)), step=5.0)
            etp_benev = st.number_input("Équivalent ETP bénévoles nécessaires à l'exploitation quotidienne", min_value=0.0, value=float(p.get("etp_benev", 1.5)), step=0.5)
            cout_etp = st.number_input("Coût chargé annuel d'un ETP salarié de remplacement (k€)", min_value=22.0, value=float(p.get("cout_etp", 34.0)), step=2.0)
            s_tarif = st.slider("Capacité des clients/usagers à absorber +10% de hausse tarifaire (/5)", 1, 5, int(p.get("s_tarif", 3)))

        cout_cache = locaux_gratuits + (etp_benev * cout_etp)
        ebe_complet = ebe_compta - cout_cache
        surcout_echelle = max(0.0, -ebe_complet * (mult_cible - 1.0))

        m1, m2, m3 = st.columns(3)
        m1.metric("Part Marchande", f"{(ca_marchand / max(1.0, budget_ke)) * 100:.1f} %")
        m2.metric("Coûts cachés hors bilan", f"{cout_cache:.0f} k€/an")
        m3.metric("EBE en Coût Complet Réel", f"{ebe_complet:+.0f} k€", delta=f"Surcoût échelle : {surcout_echelle:.0f} k€/an" if surcout_echelle > 0 else "Sain", delta_color="inverse" if surcout_echelle > 15 else "normal")

    with t3:
        with st.expander("➕ Ajouter une convention publique, subvention ou contrat marchand (avec PDF optionnel)"):
            f1, f2, f3 = st.columns(3)
            nom_conv = f1.text_input("Financeur / Client", placeholder="Ex: CPOM Département / Marché réservé EPCI")
            nat_conv = f2.selectbox("Nature de ressource", ["Recette marchande privée", "Commande publique", "Subvention / Aide réglementée", "Subvention annuelle discrétionnaire"])
            mnt_conv = f3.number_input("Montant annuel (k€)", min_value=1.0, value=60.0, step=5.0)
            f4, f5 = st.columns(2)
            ech_conv = f4.date_input("Date d'échéance de l'engagement signé", value=date.today() + timedelta(days=365))
            src_conv = f5.selectbox("Qualité de la preuve", list(FIABILITE_SOURCE.keys()), key=f"src_ess_{audit_id}")
            obs_conv = st.text_input("Conditions de renouvellement / Vigilance")
            up_conv = st.file_uploader("Joindre la convention ou contrat signé (Supabase Storage)", type=["pdf", "docx", "xlsx"], key=f"up_ess_{audit_id}")

            if st.button("💾 Enregistrer la ressource", key=f"btn_conv_{audit_id}") and nom_conv:
                ajouter_preuve(
                    audit_id,
                    {
                        "pilier_ou_nature": nat_conv,
                        "intitule_piece": nom_conv,
                        "montant_annuel_ke": mnt_conv,
                        "date_reference": ech_conv,
                        "type_source": src_conv,
                        "indice_probant": FIABILITE_SOURCE.get(src_conv, 0.5),
                        "constat": obs_conv,
                    },
                    file_bytes=up_conv.getvalue() if up_conv else None,
                    filename=up_conv.name if up_conv else "",
                )
                st.rerun()

        raw_convs = lister_preuves(audit_id)
        rows_c = []
        tot_r = 0.0
        sec_12 = 0.0
        pond_fiab = 0.0
        auj = date.today()
        for c in raw_convs:
            d_ech = date.fromisoformat(str(c["date_reference"])[:10])
            mois_r = round((d_ech - auj).days / 30.4375, 1)
            mnt = float(c.get("montant_annuel_ke", 0.0))
            fiab = FIABILITE_SOURCE.get(c["type_source"], 0.5)
            tot_r += mnt
            pond_fiab += mnt * fiab
            if mois_r >= 12 and fiab >= 0.65:
                sec_12 += mnt
            rows_c.append({
                "id": c.get("id", ""),
                "Financeur / Client": c["intitule_piece"],
                "Nature": c["pilier_ou_nature"],
                "Montant (k€/an)": mnt,
                "Échéance": d_ech.strftime("%d/%m/%Y"),
                "Mois restants": mois_r,
                "Preuve": c["type_source"],
                "Archive Cloud": "📎 Oui" if c.get("storage_path") else "—",
                "Statut": "🟢 Sécurisé" if (mois_r >= 12 and fiab >= 0.65) else "🔴 Falaise <12m / Non signé",
            })

        df_c = pd.DataFrame(rows_c)
        if not df_c.empty:
            st.dataframe(df_c.drop(columns=["id"]), use_container_width=True)
            dc1, dc2 = st.columns([3, 1])
            c_del = dc1.selectbox("Retirer une ligne", [""] + [f"{r['Financeur / Client']} ({r['id']})" for r in rows_c])
            if dc2.button("🗑️ Retirer") and c_del:
                supprimer_preuve(audit_id, c_del.split("(")[-1].rstrip(")"))
                st.rerun()
            pct_12 = round((sec_12 / max(1.0, tot_r)) * 100, 1)
            fiab_moy = round(pond_fiab / max(1.0, tot_r), 2)
        else:
            st.info("Ajoutez les principales conventions et recettes marchandes pour calculer le risque de falaise budgétaire à 12 mois.")
            pct_12 = float(p.get("pct_12_fallback", 55.0))
            fiab_moy = 0.75

        st.metric("Part des ressources documentées sécurisée à +12 mois", f"{pct_12:.1f} %")

    with t4:
        i1, i2 = st.columns(2)
        with i1:
            part_tertiaire = st.slider("Part des recettes issue de tâches tertiaires/administratives automatisables (saisie, routage, secrétariat...) (%)", 0, 100, int(p.get("part_tertiaire", 10)))
            s_ancrage = st.slider("Ancrage humain, manuel ou territorial non substituable (/5)", 1, 5, int(p.get("s_ancrage", 4)))
        with i2:
            s_aap = st.slider("Usage de l'IA pour alléger la rédaction d'Appels à Projets & le reporting (/5)", 1, 5, int(p.get("s_aap", 3)))
            s_rgpd = st.slider("Protection des données sensibles des publics accompagnés (/5)", 1, 5, int(p.get("s_rgpd", 3)))
            s_gouv = st.slider("Solidité de la gouvernance (CA/Sociétariat) & relais du dirigeant (/5)", 1.0, 5.0, float(p.get("s_gouv", 3.5)), 0.5)

        note_ia_ess = round(max(1.0, min(5.0, 0.40 * s_ancrage + 0.35 * s_aap + 0.25 * s_rgpd - (part_tertiaire / 100.0) * 3.0 + 0.5)), 2)
        st.info(f"**Note Résilience & Soulagement IA ESS :** `{note_ia_ess:.2f} / 5`")

    with t5:
        n_p1 = round(0.6 * s_besoin + 0.4 * s_coop, 2)
        n_p2 = round(max(1.0, min(5.0, 3.5 + (ebe_complet / max(15.0, budget_ke * 0.08)))), 2)
        n_p3 = round(max(1.0, min(5.0, (pct_12 / 22.0) * fiab_moy + 0.8)), 2)

        map_ess = {
            "Besoin_Territorial": ("1. Besoin Territorial & Coopération", n_p1),
            "Verite_Couts": ("2. Vérité des Coûts & Passage à l'Échelle", n_p2),
            "Anti_Falaise": ("3. Visibilité Pluriannuelle & Conventions", n_p3),
            "Solvabilite_Marchande": ("4. Solvabilité Marchande & Tarif", float(s_tarif)),
            "Gouvernance": ("5. Gouvernance & Relais Humain", float(s_gouv)),
            "Impact_IA": ("6. Résilience Métier & Levier IA Support", note_ia_ess),
        }

        syn_ess = []
        score_tot = 0.0
        for k_pil, w in poids_ess.items():
            lbl, val = map_ess[k_pil]
            pts = round((val / 5.0) * w * 100, 1)
            score_tot += pts
            syn_ess.append({"Pilier ESS": lbl, "Pondération": f"{int(w * 100)}%", "Note (/5)": val, "Points (/100)": pts})

        score_tot = round(score_tot, 1)
        rf_ess = int(ebe_complet < -budget_ke * 0.20) + int(pct_12 < 30.0) + int(part_tertiaire >= 50) + int(s_rgpd == 1)

        if rf_ess > 0:
            avis = "🔴 AJOURNEMENT / INGÉNIERIE PRÉALABLE (DLA / Consolidation avant financement)"
        elif score_tot >= ref_cfg["seuil_favorable"]:
            avis = "🟢 FAVORABLE (Modèle hybride sain & utilité territoriale prouvée)"
        elif score_tot >= 56.0:
            avis = "🟠 FAVORABLE SOUS CONDITIONS (Sécurisation conventions / Tranchage)"
        else:
            avis = "🔴 DÉFAVORABLE EN L'ÉTAT (Effet ciseau trop élevé)"

        c1, c2, c3 = st.columns(3)
        c1.metric("Score Global ESS (/100)", f"{score_tot:.1f}")
        c2.metric("Surcoût d'échelle caché (Pont Finance)", f"{surcout_echelle:.0f} k€/an")
        c3.metric("Alertes Critiques", str(rf_ess))
        st.subheader(f"Orientation : {avis}")

        df_syn_e = pd.DataFrame(syn_ess)
        g1, g2 = st.columns([1, 1.2])
        with g1:
            fig = go.Figure(go.Scatterpolar(
                r=[r["Note (/5)"] for r in syn_ess] + [syn_ess[0]["Note (/5)"]],
                theta=[r["Pilier ESS"][:22] for r in syn_ess] + [syn_ess[0]["Pilier ESS"][:22]],
                fill="toself",
            ))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 5])), height=340, margin=dict(t=25, b=25))
            st.plotly_chart(fig, use_container_width=True)
        with g2:
            st.dataframe(df_syn_e, use_container_width=True)

        recos = [
            f"Cadre d'audit : {ref_choisi}.",
            f"Pont Outil Financier : réintégrer {cout_cache:.0f} k€/an d'apports hors bilan (surcoût d'échelle estimé à {surcout_echelle:.0f} k€/an).",
            f"Visibilité conventionnelle : {pct_12:.1f}% sécurisés à +12 mois.",
            "Pont Outil RH : vérifier la charge mentale dirigeant/équipes et encadrer l'usage de l'IA sur les données bénéficiaires.",
        ]

        b1, b2 = st.columns(2)
        if b1.button("☁️ Sauvegarder l'audit ESS dans Supabase", type="primary", use_container_width=True):
            maj_metadonnees_mission(audit_id, {"referentiel_mission": ref_choisi, "code_postal": cp_ess})
            ok = sauvegarder_assessment(audit_id, {
                "payload_json": {
                    "budget_ke": budget_ke, "mots_cles": mots_cles, "s_besoin": s_besoin, "s_coop": s_coop,
                    "ca_marchand": ca_marchand, "ebe_compta": ebe_compta, "mult_cible": mult_cible,
                    "locaux_gratuits": locaux_gratuits, "etp_benev": etp_benev, "cout_etp": cout_etp, "s_tarif": s_tarif,
                    "part_tertiaire": part_tertiaire, "s_ancrage": s_ancrage, "s_aap": s_aap, "s_rgpd": s_rgpd, "s_gouv": s_gouv,
                    "ecosysteme_snapshot": df_eco.to_dict(orient="records") if not df_eco.empty else [],
                },
                "score_brut": score_tot,
                "score_ajuste": score_tot,
                "nb_red_flags": rf_ess,
                "avis_recommande": avis,
                "haircut_ca_pct": f"Surcoût caché {cout_cache:.0f} k€/an",
                "stress_prix_ia_pct": -float(part_tertiaire * 0.3),
                "surcout_echelle_ess_ke": surcout_echelle,
            })
            if ok:
                st.success("Audit ESS sauvegardé dans Supabase !")

        xlsx_ess = generer_classeur_excel_comite(
            titre_rapport=f"RAPPORT D'AUDIT ÉCOSYSTÈME, MODÈLE HYBRIDE & IA — {mission['nom_cible']}",
            metadonnees={
                "Structure ESS": mission["nom_cible"],
                "Cadre de mission": ref_choisi,
                "Date": date.today().strftime("%d/%m/%Y"),
                "Budget annuel (k€)": budget_ke,
                "Score Global (/100)": score_tot,
                "EBE Coût Complet Réel (k€)": ebe_complet,
                "Orientation": avis,
            },
            df_synthese=df_syn_e,
            df_preuves=df_c.drop(columns=["id"]) if not df_c.empty else pd.DataFrame(),
            df_ecosysteme=df_eco,
            recommandations=recos,
        )
        b2.download_button(
            "📥 Exporter le Rapport Excel (.xlsx)",
            data=xlsx_ess,
            file_name=f"Audit_ESS_{mission['nom_cible'].replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
