# -*- coding: utf-8 -*-
"""
APPLICATION 1 : PLATEFORME D'AUDIT MARCHÉ & IMPACT IA — VOLET PME / ETI / SEM (CDC)
Croise automatiquement :
1. Le Déclaratif du Business Plan dirigeant
2. La Réalité sectorielle & concurrentielle (API Recherche Entreprises data.gouv, BODACC, normes OPALE BdF)
3. La Datation et la force probante des pièces de la Data Room
4. Le Crash-Test IA (Substitution, Déflation tarifaire, Bascule CAPEX/OPEX, AI Act)
"""

from datetime import date, timedelta
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from moteur_commun_cdc import (
    FIABILITE_SOURCE,
    calculer_poids_preuve,
    rechercher_entreprise_siren,
    scanner_ecosysteme_territorial,
    verifier_alertes_bodacc,
    obtenir_demographie_bassin,
    generer_classeur_excel_comite,
)

st.set_page_config(
    page_title="Audit CDC — Plateforme PME & Sociétés",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏛️ Audit Positionnement Marché & IA — Cibles PME / SEM / Industrie (CDC)")
st.caption(
    "Plateforme locale d'aide à la décision croisant Déclaratif Business Plan, "
    "Open Data Concurrents (INSEE / RNE / BODACC), Normes OPALE Banque de France et Datation des Preuves."
)

# --- BARRE LATÉRALE : IDENTIFICATION CIBLE & PARAMÈTRES ---
with st.sidebar:
    st.header("1. Identification de la PME")
    siren_input = st.text_input("SIREN ou Nom de la cible", value="", placeholder="Ex: 552100554 ou Nom SAS")
    nom_dossier = st.text_input("Nom du dossier d'audit", value="Cible PME Croissance SAS")
    code_postal_cible = st.text_input("Code postal d'implantation", value="35000")
    code_naf_cible = st.text_input("Code NAF (ajustable)", value="62.02A")
    profil_pond = st.selectbox(
        "Profil de pondération CDC",
        [
            "Standard PME (Équilibré)",
            "Industrie & Transition Écologique",
            "Infrastructures / SEM / Immobilier",
            "Services B2B / Tech / Conseil"
        ]
    )
    montant_cdc = st.number_input("Ticket CDC envisagé (k€)", min_value=50, value=1500, step=100)
    horizon_ans = st.slider("Horizon d'investissement CDC (ans)", 3, 12, 7)

    if siren_input:
        res_cible = rechercher_entreprise_siren(siren_input, limite=3)
        if res_cible:
            c0 = res_cible[0]
            st.success(f"Trouvé : {c0['nom']} ({c0['commune']})")
            st.write(f"**NAF :** `{c0['naf']}` | **Création :** `{c0['date_creation']}`")
            if c0["ca_publie"]:
                st.write(f"**Dernier CA publié ({c0['dernier_exercice']}) :** `{c0['ca_publie']:,.0f} €`")
            alertes_b = verifier_alertes_bodacc(c0["siren"])
            nb_proc = sum(1 for a in alertes_b if a["critique"] == "Oui")
            if nb_proc > 0:
                st.error(f"🚨 {nb_proc} annonce(s) de procédure collective au BODACC !")

# Table des pondérations selon profil
PONDERATIONS_PME = {
    "Standard PME (Équilibré)": {"Marché": 0.22, "Concurrence": 0.18, "Traction": 0.22, "Doctrine_CDC": 0.15, "Execution": 0.08, "Impact_IA": 0.15},
    "Industrie & Transition Écologique": {"Marché": 0.22, "Concurrence": 0.22, "Traction": 0.20, "Doctrine_CDC": 0.18, "Execution": 0.06, "Impact_IA": 0.12},
    "Infrastructures / SEM / Immobilier": {"Marché": 0.25, "Concurrence": 0.18, "Traction": 0.20, "Doctrine_CDC": 0.22, "Execution": 0.05, "Impact_IA": 0.10},
    "Services B2B / Tech / Conseil": {"Marché": 0.18, "Concurrence": 0.15, "Traction": 0.22, "Doctrine_CDC": 0.13, "Execution": 0.10, "Impact_IA": 0.22},
}[profil_pond]

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📡 1. Réalité Concurrents & Normes (Open Data / OPALE)",
    "⏳ 2. Preuves, Datation & Dissonance BP",
    "🤖 3. Crash-Test Impact IA",
    "🎯 4. Scoring des 6 Piliers & Red Flags",
    "📊 5. Synthèse Comité & Export Excel"
])

# Initialisation session state pour les concurrents et les preuves
if "df_concurrents_pme" not in st.session_state:
    st.session_state.df_concurrents_pme = pd.DataFrame()

if "preuves_pme" not in st.session_state:
    st.session_state.preuves_pme = [
        {"Pilier": "Marché", "Pièce": "Étude sectorielle Xerfi / Observatoire", "Date_piece": date.today() - timedelta(days=420), "Type_source": "Étude externe / Benchmark sectoriel", "Constat": "Croissance sous-jacente +4%/an"},
        {"Pilier": "Traction", "Pièce": "Contrats-cadres Top 5 clients + Balance âgée", "Date_piece": date.today() - timedelta(days=45), "Type_source": "Preuve opposable (Contrat signé / Liasse / OPALE BdF / Convention)", "Constat": "60% récurrent vérifié"},
        {"Pilier": "Concurrence", "Pièce": "Rapport OPALE Banque de France remis par le dirigeant", "Date_piece": date.today() - timedelta(days=120), "Type_source": "Preuve opposable (Contrat signé / Liasse / OPALE BdF / Convention)", "Constat": "Marge d'EBE au 3e quartile"},
        {"Pilier": "Execution", "Pièce": "Pipeline commercial CRM N+1", "Date_piece": date.today() - timedelta(days=30), "Type_source": "Document interne non audité (Excel / CRM brut)", "Constat": "Beaucoup de devis non signés"},
        {"Pilier": "Impact_IA", "Pièce": "Feuille de route SI / IA & Charte RGPD", "Date_piece": date.today() - timedelta(days=60), "Type_source": "Déclaratif dirigeant (Oral / Pitch)", "Constat": "Pas de charte formalisée"},
    ]

# ==============================================================================
# ONGLET 1 : RÉALITÉ CONCURRENTS & NORMES (OPEN DATA + OPALE BdF)
# ==============================================================================
with tab1:
    st.subheader("A. Scan en direct des concurrents réels (API État / RNE / BODACC)")
    col_s1, col_s2, col_s3, col_s4 = st.columns([2, 1, 2, 1])
    with col_s1:
        filtre_naf = st.text_input("Code NAF à scanner", value=code_naf_cible)
    with col_s2:
        filtre_dep = st.text_input("Département (ex: 35, 44, vide=France)", value=code_postal_cible[:2] if len(code_postal_cible) >= 2 else "")
    with col_s3:
        sirens_manuels = st.text_input("OU Panier de SIREN concurrents précis (séparés par virgule)", placeholder="Ex: 380129866, 412345678")
    with col_s4:
        st.write("")
        st.write("")
        lancer_scan = st.button("🔍 Interroger l'Open Data", use_container_width=True)

    if lancer_scan:
        lignes = []
        if sirens_manuels.strip():
            for s in sirens_manuels.split(","):
                lignes.extend(rechercher_entreprise_siren(s.strip(), limite=1))
        else:
            lignes = scanner_ecosysteme_territorial(
                departement=filtre_dep,
                activite_principale=filtre_naf,
                limite=20
            )
        if lignes:
            st.session_state.df_concurrents_pme = pd.DataFrame(lignes)
        else:
            st.warning("Aucun résultat retourné (vérifiez la connexion Internet ou élargissez le code NAF / département).")

    bassin = obtenir_demographie_bassin(code_postal_cible)
    if bassin:
        st.info(
            f"📍 **Bassin démographique ({bassin.get('commune_principale')})** — "
            f"Population Code Postal : **{bassin.get('population_code_postal', 0):,} hab.** | "
            f"EPCI ({bassin.get('epci')}) : **{bassin.get('population_epci', 0):,} hab.**"
        )

    if not st.session_state.df_concurrents_pme.empty:
        df_c = st.session_state.df_concurrents_pme
        cols_aff = ["siren", "nom", "commune", "naf", "etp_estime", "dernier_exercice", "ca_publie", "resultat_net_publie", "tcac_historique_pct", "ca_par_etp_estime"]
        st.dataframe(df_c[cols_aff], use_container_width=True)

    st.divider()
    st.subheader("B. Confrontation Déclaratif Business Plan vs Normes Sectorielles (OPALE BdF / Concurrents)")
    c_bp, c_norm = st.columns(2)
    with c_bp:
        st.markdown("##### 🗣️ Promesses du Dirigeant (Business Plan)")
        tcac_bp = st.number_input("Croissance annuelle moyenne du CA promise au BP (%/an)", value=18.0, step=1.0)
        ebe_bp = st.number_input("Taux d'EBE / EBITDA cible au BP (% du CA)", value=16.0, step=0.5)
        ca_etp_bp = st.number_input("Productivité cible au BP : CA par ETP (k€/salarié)", value=165.0, step=5.0)
        part_client1 = st.slider("Poids réel du 1er client / donneur d'ordre (% du CA)", 0, 100, 28)
        part_ferme_n1 = st.slider("Part du CA N+1 couverte par contrats fermes signés (hors LOI) (%)", 0, 100, 55)

    with c_norm:
        st.markdown("##### 🏛️ Réalité du Secteur (Rapport OPALE BdF / Médiane Concurrents)")
        # Pré-remplissage intelligent si le scan concurrents a trouvé des CA publiés
        med_tcac_def = 4.5
        med_ca_etp_def = 130.0
        if not st.session_state.df_concurrents_pme.empty:
            s_tcac = st.session_state.df_concurrents_pme["tcac_historique_pct"].dropna()
            s_prod = st.session_state.df_concurrents_pme["ca_par_etp_estime"].dropna()
            if not s_tcac.empty:
                med_tcac_def = float(s_tcac.median())
            if not s_prod.empty:
                med_ca_etp_def = float(s_prod.median() / 1000.0)

        tcac_secteur = st.number_input("Croissance médiane du secteur / concurrents (%/an)", value=med_tcac_def, step=0.5)
        ebe_secteur = st.number_input("Médiane sectorielle EBE / EBITDA — Source OPALE BdF (% du CA)", value=9.5, step=0.5)
        ca_etp_secteur = st.number_input("Productivité médiane du secteur : CA par ETP (k€)", value=med_ca_etp_def, step=5.0)
        nb_defaillances_locales = st.number_input("Concurrents en procédure collective repérés au BODACC", min_value=0, value=0, step=1)

    # Calcul automatique des écarts de sincérité
    ecart_croissance = tcac_bp - tcac_secteur
    ecart_ebe = ebe_bp - ebe_secteur
    ratio_productivite = (ca_etp_bp / max(1.0, ca_etp_secteur) - 1.0) * 100

    k1, k2, k3 = st.columns(3)
    k1.metric("Spread de Croissance (BP vs Secteur)", f"{ecart_croissance:+.1f} pts/an", delta="Optimisme élevé" if ecart_croissance > 10 else "Soutenable", delta_color="inverse" if ecart_croissance > 10 else "normal")
    k2.metric("Spread de Marge EBE (BP vs OPALE)", f"{ecart_ebe:+.1f} pts", delta="À justifier par actif rare" if ecart_ebe > 6 else "Aligné norme", delta_color="inverse" if ecart_ebe > 6 else "normal")
    k3.metric("Écart Productivité CA/ETP", f"{ratio_productivite:+.1f} %", delta="Vérifier levier IA / sous-traitance" if ratio_productivite > 25 else "Cohérent RH", delta_color="inverse" if ratio_productivite > 25 else "normal")


# ==============================================================================
# ONGLET 2 : PREUVES, DATATION & DÉPRÉCIATION TEMPORELLE
# ==============================================================================
with tab2:
    st.subheader("Registre des Preuves Data Room & Calculateur d'Obsolescence")
    st.markdown(
        "Chaque pièce reçue subit une **décote mathématique d'ancienneté** au-delà de 6 mois "
        "et une pondération selon son **indépendance**. Une note de pilier élevée appuyée sur une preuve périmée ou déclarative est pénalisée."
    )
    demi_vie = st.slider("Demi-vie d'obsolescence d'une étude de marché dans ce secteur (en mois)", 12, 48, 24)

    with st.expander("➕ Ajouter une pièce justificative au dossier"):
        cp1, cp2, cp3 = st.columns(3)
        n_pil = cp1.selectbox("Pilier rattaché", list(PONDERATIONS_PME.keys()))
        n_nom = cp2.text_input("Intitulé du document", placeholder="Ex: Export Balance Âgée Clients")
        n_dat = cp3.date_input("Date d'émission de la donnée", value=date.today())
        cp4, cp5 = st.columns(2)
        n_src = cp4.selectbox("Niveau d'indépendance de la source", list(FIABILITE_SOURCE.keys()))
        n_obs = cp5.text_input("Constat clé de l'auditeur")
        if st.button("Enregistrer la preuve") and n_nom:
            st.session_state.preuves_pme.append({
                "Pilier": n_pil, "Pièce": n_nom, "Date_piece": n_dat, "Type_source": n_src, "Constat": n_obs
            })

    lignes_calc_preuves = []
    for p in st.session_state.preuves_pme:
        res_p = calculer_poids_preuve(p["Date_piece"], p["Type_source"], demi_vie_mois=float(demi_vie))
        lignes_calc_preuves.append({
            "Pilier": p["Pilier"],
            "Pièce justificative": p["Pièce"],
            "Date": p["Date_piece"].strftime("%d/%m/%Y"),
            "Âge (mois)": res_p["age_mois"],
            "Source": p["Type_source"],
            "Fiabilité Source": res_p["fiabilite_base"],
            "Fraîcheur Temporelle": res_p["facteur_fraicheur"],
            "Indice Probant (/1.00)": res_p["poids_probant"],
            "Statut": "🟢 Solide" if res_p["poids_probant"] >= 0.70 else ("🟠 À actualiser" if res_p["poids_probant"] >= 0.45 else "🔴 Périmé / Faible"),
            "Constat": p["Constat"]
        })
    df_preuves_calc = pd.DataFrame(lignes_calc_preuves)
    st.dataframe(df_preuves_calc, use_container_width=True)
    indice_probant_global = float(df_preuves_calc["Indice Probant (/1.00)"].mean()) if not df_preuves_calc.empty else 0.5
    st.metric("Indice Moyen de Solidité Documentaire du Dossier", f"{indice_probant_global * 100:.0f} / 100")


# ==============================================================================
# ONGLET 3 : CRASH-TEST IMPACT IA (PME)
# ==============================================================================
with tab3:
    st.subheader("Évaluation de la Résilience et du Levier de Marge IA")
    cia1, cia2 = st.columns(2)
    with cia1:
        ia_subst = st.slider("1. Immunité du métier face à la substitution IA (1=Automatisable par le client, 5=Actif physique/complexe protégé)", 1, 5, 4)
        ia_prix = st.slider("2. Résilience du mode de facturation (1=Régie au temps passé menacée, 5=Forfait valeur / Actif indexé)", 1, 5, 4)
        ia_prod = st.slider("3. Déploiement interne & Gains d'EBITDA chiffrés (1=Aucun / Gadget, 5=En production avec ROI mesuré)", 1, 5, 3)
    with cia2:
        ia_data = st.slider("4. Patrimoine Data propriétaire & Propreté SI (1=Excel dispersés, 5=Base métier exclusive et propre)", 1, 5, 3)
        ia_conf = st.slider("5. Conformité AI Act, RGPD, Shadow AI & Souveraineté (1=Shadow AI sauvage, 5=Gouvernance & Cloud UE)", 1, 5, 3)
        part_ca_regie = st.slider("Part du chiffre d'affaires facturée au temps passé / jour-homme (%)", 0, 100, 20)

    note_ia_sur_5 = round(0.35 * ia_subst + 0.25 * ia_prix + 0.20 * ia_prod + 0.10 * ia_data + 0.10 * ia_conf, 2)
    axe_menace = round(0.58 * ia_subst + 0.42 * ia_prix, 2)
    axe_adoption = round(0.50 * ia_prod + 0.25 * ia_data + 0.25 * ia_conf, 2)

    if axe_menace >= 3.2 and axe_adoption >= 3.0:
        quadrant_ia = "1. Modèle Sanctuarisé & Optimisé (Bonus valorisation)"
    elif axe_menace < 3.2 and axe_adoption >= 3.2:
        quadrant_ia = "2. Modèle en Mutation Agile (Suivi de jalons trimestriels)"
    elif axe_menace >= 3.2 and axe_adoption < 3.0:
        quadrant_ia = "3. Modèle en Retard d'Exécution (CAPEX/OPEX de mise à niveau requis)"
    else:
        quadrant_ia = "4. Zone d'Obsolescence Critique (Décote sévère ou No-Go)"

    stress_prix_ia_pct = -round((part_ca_regie / 100.0) * (6 - ia_prix) * 5.0, 1)
    st.info(f"**Profil Matriciel IA :** {quadrant_ia} | **Note Pilier IA :** `{note_ia_sur_5:.2f} / 5` | **Stress-test Prix recommandé dans l'outil Financier :** `{stress_prix_ia_pct}%`")


# ==============================================================================
# ONGLET 4 : SCORING DES PILIERS MARCHÉ & RED FLAGS
# ==============================================================================
with tab4:
    st.subheader("Notation Auditeur (Piliers 1 à 5) & Contrôle des Red Flags")
    cs1, cs2 = st.columns(2)
    with cs1:
        n_marche = st.slider("Pilier 1 — Profondeur & Dynamique du Marché (/5)", 1.0, 5.0, 3.8, 0.2)
        n_concu = st.slider("Pilier 2 — Intensité Concurrentielle & Barrières (/5)", 1.0, 5.0, 3.6, 0.2)
        n_tract = st.slider("Pilier 3 — Proposition de Valeur, Récurrence & Pricing (/5)", 1.0, 5.0, 3.8, 0.2)
    with cs2:
        n_cdc = st.slider("Pilier 4 — Alignement Doctrine CDC & Investisseur Avisé (/5)", 1.0, 5.0, 4.2, 0.2)
        n_exec = st.slider("Pilier 5 — Crédibilité Go-to-Market vs Moyens RH (/5)", 1.0, 5.0, 3.2, 0.2)

    st.markdown("##### 🚨 Red Flags Éliminatoires Comité")
    rf1 = st.checkbox("Mirage du carnet de commandes (LOI non engageantes comptées en CA ferme)", value=(part_ferme_n1 < 30 and tcac_bp > 20))
    rf2 = st.checkbox("Dépendance mono-client > 45% sans contrat pluriannuel ferme", value=(part_client1 > 45))
    rf3 = st.checkbox("Risque d'éviction d'acteurs privés / Aide d'État (Absence de carence de marché)", value=False)
    rf4 = st.checkbox("AI-Washing sur le multiple de valorisation ou risque AI Act Haut Risque non géré", value=(ia_conf == 1))
    nb_rf = sum([rf1, rf2, rf3, rf4])


# ==============================================================================
# ONGLET 5 : SYNTHÈSE COMITÉ & EXPORT EXCEL
# ==============================================================================
with tab5:
    notes_brutes = {
        "Marché": n_marche,
        "Concurrence": n_concu,
        "Traction": n_tract,
        "Doctrine_CDC": n_cdc,
        "Execution": n_exec,
        "Impact_IA": note_ia_sur_5,
    }

    # Calcul de la note ajustée de la fraîcheur/qualité des preuves par pilier
    lignes_syn = []
    score_brut_100 = 0.0
    score_ajuste_100 = 0.0

    for pil, poids in PONDERATIONS_PME.items():
        nb = notes_brutes[pil]
        sub_p = df_preuves_calc[df_preuves_calc["Pilier"] == pil]
        fiab_pil = float(sub_p["Indice Probant (/1.00)"].mean()) if not sub_p.empty else 0.60
        # Si l'auditeur met une note > 3.5 sans preuve solide (<0.55), décote de prudence automatique
        malus_preuve = max(0.0, (nb - 3.0) * (0.65 - fiab_pil) * 0.8) if fiab_pil < 0.65 and nb > 3.0 else 0.0
        na = round(max(1.0, nb - malus_preuve), 2)

        pts_b = round((nb / 5.0) * poids * 100, 1)
        pts_a = round((na / 5.0) * poids * 100, 1)
        score_brut_100 += pts_b
        score_ajuste_100 += pts_a

        lignes_syn.append({
            "Pilier": pil,
            "Pondération": f"{int(poids * 100)}%",
            "Note Brute (/5)": nb,
            "Solidité Preuves": round(fiab_pil, 2),
            "Note Ajustée Preuves (/5)": na,
            "Points Comité (/100)": pts_a
        })

    # Pénalité additionnelle si dissonance forte entre BP et réalité sectorielle
    penalite_dissonance = 0.0
    if ecart_croissance > 12.0 and part_ferme_n1 < 50:
        penalite_dissonance += 5.0
    if nb_defaillances_locales >= 2:
        penalite_dissonance += 3.0

    score_final = round(max(0.0, score_ajuste_100 - penalite_dissonance), 1)

    if nb_rf > 0:
        avis_comite = "🔴 NO-GO / AJOURNEMENT (Red Flag critique actif)"
    elif score_final >= 76:
        avis_comite = "🟢 AVIS FAVORABLE (Positionnement robuste & documenté)"
    elif score_final >= 60:
        avis_comite = "🟠 FAVORABLE SOUS CONDITIONS SUSPENSIVES & DÉCOTE BP"
    else:
        avis_comite = "🔴 AVIS DÉFAVORABLE (Risque marché / exécution excessif)"

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Score Brut (/100)", f"{score_brut_100:.1f}")
    m2.metric("Score Ajusté Preuves & Réalité (/100)", f"{score_final:.1f}", delta=f"{score_final - score_brut_100:+.1f} pts ajustement")
    m3.metric("Red Flags Actifs", str(nb_rf))
    decote_ca_fin = "0% à -5%" if score_final >= 76 else ("-15% sur CA BP" if score_final >= 60 else "-25% à -35% sur CA BP")
    m4.metric("Haircut Financier Recommandé", decote_ca_fin)

    st.subheader(f"Décision Recommandée : {avis_comite}")

    df_syn_out = pd.DataFrame(lignes_syn)
    col_g, col_t = st.columns([1, 1.2])
    with col_g:
        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=[r["Note Brute (/5)"] for r in lignes_syn] + [lignes_syn[0]["Note Brute (/5)"]],
            theta=[r["Pilier"] for r in lignes_syn] + [lignes_syn[0]["Pilier"]],
            fill="toself", name="Note Brute"
        ))
        fig.add_trace(go.Scatterpolar(
            r=[r["Note Ajustée Preuves (/5)"] for r in lignes_syn] + [lignes_syn[0]["Note Ajustée Preuves (/5)"]],
            theta=[r["Pilier"] for r in lignes_syn] + [lignes_syn[0]["Pilier"]],
            fill="toself", name="Note Ajustée des Preuves"
        ))
        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 5])), height=380, margin=dict(t=30, b=30))
        st.plotly_chart(fig, use_container_width=True)
    with col_t:
        st.dataframe(df_syn_out, use_container_width=True)

    recommandations = [
        f"Appliquer un stress-test chiffre d'affaires de {decote_ca_fin} et un stress-test prix IA de {stress_prix_ia_pct}% dans l'outil d'analyse financière.",
        f"Profil IA identifié : {quadrant_ia}. Vérifier le passage des licences IA en OPEX dans l'EBITDA normatif.",
        f"Spread de croissance BP vs Secteur de {ecart_croissance:+.1f} pts/an : exiger le détail signé couvrant les {100 - part_ferme_n1}% du CA N+1 non sécurisés.",
        "Croiser l'écart de productivité CA/ETP avec le plan d'embauche et le budget formation dans l'outil d'audit RH."
    ]
    for r in recommandations:
        st.write(f"- {r}")

    excel_bytes = generer_classeur_excel_comite(
        titre_rapport=f"AUDIT POSITIONNEMENT MARCHÉ & IA (PME) — {nom_dossier}",
        metadonnees={
            "Dossier": nom_dossier,
            "Date d'audit": date.today().strftime("%d/%m/%Y"),
            "Profil de pondération": profil_pond,
            "Ticket CDC envisagé (k€)": montant_cdc,
            "Score Final Ajusté (/100)": score_final,
            "Avis Comité": avis_comite,
            "Décote CA recommandée (Outil Financier)": decote_ca_fin,
        },
        df_synthese=df_syn_out,
        df_preuves=df_preuves_calc,
        df_ecosysteme=st.session_state.df_concurrents_pme,
        recommandations=recommandations
    )
    st.download_button(
        label="📥 Télécharger le Dossier Complet Comité (.xlsx)",
        data=excel_bytes,
        file_name=f"Audit_CDC_PME_{nom_dossier.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
