# -*- coding: utf-8 -*-
"""
APPLICATION 2 : PLATEFORME D'AUDIT MARCHÉ, ÉCOSYSTÈME & IA — PETITES STRUCTURES ATYPIQUES DE L'ESS (CDC)
Conçue pour s'adapter à TOUTE activité ESS (associations, SCIC, SCOP, SIAE, EA, ESUS, tiers-lieux, réemploi, care, culture...)
sans dépendre du code NAF ni de bilans Diane inexistants :
1. Radar d'écosystème local par mots-clés d'Objet Social (RNA Associations + Entreprises ESS + Démographie Bassin)
2. Crash-Test de "l'Hybridation en trompe-l'œil" (recalcul du vrai coût complet hors bénévolat, locaux gratuits et aides non extensibles)
3. Analyseur de "Falaise Budgétaire" & Datation des conventions publiques / agréments / preuves
4. Module IA "Double Tranchant ESS" (Menace sur prestations tertiaires d'insertion/EA vs Soulagement administratif AAP/reporting)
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
    obtenir_demographie_bassin,
    generer_classeur_excel_comite,
)

st.set_page_config(
    page_title="Audit CDC — Plateforme Petites Structures ESS",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🤝 Audit Besoin Territorial, Modèle Hybride & IA — Structures Atypiques de l'ESS (CDC)")
st.caption(
    "Outil agnostique adapté à toutes les petites structures de l'ESS (Associations, SCIC, SCOP, ESUS, SIAE, EA) : "
    "Radar par mots-clés d'objet social, Crash-Test du coût complet hors aides cachées, Falaise des conventions et Impact IA."
)

# --- BARRE LATÉRALE : PROFIL AGNOSTIQUE DE LA STRUCTURE ESS ---
with st.sidebar:
    st.header("1. Identité de la structure ESS")
    id_ess = st.text_input("SIREN, n° RNA (W...) ou Nom", value="", placeholder="Ex: W353000000 ou SCIC...")
    nom_ess = st.text_input("Nom de la structure auditée", value="Association / SCIC Territoire Solidaire")
    statut_jur = st.selectbox(
        "Statut juridique & Instrument CDC",
        [
            "Association loi 1901 (Titres associatifs / Prêt subordonné)",
            "SCIC / SCOP (Parts sociales / Titres participatifs)",
            "Société commerciale agrée ESUS (Actions / OC)",
            "SIAE / Entreprise Adaptée (Quasi-fonds propres)"
        ]
    )
    cp_ess = st.text_input("Code postal du bassin de vie", value="35410")
    etp_ess = st.number_input("Effectif salarié actuel (ETP)", min_value=0.5, value=8.5, step=0.5)
    budget_actuel_ke = st.number_input("Produits d'exploitation totaux actuels (k€)", min_value=20.0, value=480.0, step=10.0)
    ticket_cdc_ke = st.number_input("Intervention CDC / Banque des Territoires sollicitée (k€)", min_value=15.0, value=150.0, step=15.0)

    if id_ess:
        res = rechercher_entreprise_siren(id_ess, limite=3)
        if res:
            e0 = res[0]
            st.success(f"{e0['nom']} ({e0['commune']})")
            badges = []
            if e0["est_ess"]:
                badges.append("ESS")
            if e0["est_association"]:
                badges.append(f"Asso {e0['id_rna']}")
            if e0["est_siae"]:
                badges.append("SIAE Insertion")
            if e0["est_qualiopi"]:
                badges.append("Qualiopi")
            if e0["est_rge"]:
                badges.append("RGE")
            st.write("**Labels Open Data :** " + (", ".join(badges) if badges else "Aucun label national détecté"))

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🗺️ 1. Radar Bassin de Vie & Écosystème (Mots-clés)",
    "⚖️ 2. Crash-Test Hybridation & Coût Complet Réel",
    "⏳ 3. Falaise des Conventions & Datation Preuves",
    "🤖 4. Impact IA (Insertion / Terrain / Support)",
    "📊 5. Synthèse Comité ESS & Export Excel"
])

if "df_eco_ess" not in st.session_state:
    st.session_state.df_eco_ess = pd.DataFrame()

if "conventions_ess" not in st.session_state:
    st.session_state.conventions_ess = [
        {"Financeur / Client": "Ventes marchandes B2C / B2B récurrentes", "Nature": "Recette marchande privée", "Montant_annuel_ke": 190.0, "Date_fin_engagement": date.today() + timedelta(days=540), "Preuve": "Preuve opposable (Contrat signé / Liasse / OPALE BdF / Convention)"},
        {"Financeur / Client": "Marché public EPCI / Clauses sociales", "Nature": "Commande publique", "Montant_annuel_ke": 95.0, "Date_fin_engagement": date.today() + timedelta(days=730), "Preuve": "Preuve opposable (Contrat signé / Liasse / OPALE BdF / Convention)"},
        {"Financeur / Client": "Aides aux postes État / Agrément", "Nature": "Subvention / Aide réglementée", "Montant_annuel_ke": 115.0, "Date_fin_engagement": date.today() + timedelta(days=365), "Preuve": "Preuve opposable (Contrat signé / Liasse / OPALE BdF / Convention)"},
        {"Financeur / Client": "Subvention Conseil Départemental / Région", "Nature": "Subvention annuelle discrétionnaire", "Montant_annuel_ke": 80.0, "Date_fin_engagement": date.today() + timedelta(days=180), "Preuve": "Déclaratif dirigeant (Oral / Pitch)"},
    ]


# ==============================================================================
# ONGLET 1 : RADAR BASSIN DE VIE & ÉCOSYSTÈME PAR MOTS-CLÉS (SANS DÉPENDRE DU CODE NAF)
# ==============================================================================
with tab1:
    st.subheader("Cartographie d'Écosystème par Mots-Clés d'Objet Social (RNA + ESS + Acteurs Privés)")
    st.markdown(
        "Les petites structures ESS ayant des activités très variables et des codes NAF fourre-tout (`94.99Z`, `88.99B`...), "
        "entrez **2 ou 3 mots-clés décrivant concrètement l'activité** pour identifier qui opère déjà sur le département ou la commune."
    )

    bassin = obtenir_demographie_bassin(cp_ess)
    if bassin:
        st.info(
            f"📍 **Ancrage Démographique ({bassin.get('commune_principale')} - {bassin.get('departement')})** — "
            f"Commune(s) CP : **{bassin.get('population_code_postal', 0):,} hab.** | "
            f"Bassin EPCI (*{bassin.get('epci')}*) : **{bassin.get('population_epci', 0):,} hab.**"
        )

    ce1, ce2, ce3, ce4 = st.columns([2.2, 1, 1.2, 1])
    with ce1:
        mots_cles_ess = st.text_input("Mots-clés métiers / objet social", value="réemploi solidaire", placeholder="Ex: mobilité rurale, habitat inclusif, maraîchage, tiers-lieu...")
    with ce2:
        dep_ess = st.text_input("Département", value=cp_ess[:2] if len(cp_ess) >= 2 else "35")
    with ce3:
        filtre_type = st.selectbox("Périmètre d'acteurs", ["Tout l'écosystème (ESS + Privé)", "Uniquement ESS (Asso/SCIC/ESUS)", "Uniquement Associations (RNA)"])
    with ce4:
        st.write("")
        st.write("")
        btn_eco = st.button("🔎 Scanner le territoire", use_container_width=True)

    if btn_eco:
        ess_only = (filtre_type == "Uniquement ESS (Asso/SCIC/ESUS)")
        asso_only = (filtre_type == "Uniquement Associations (RNA)")
        res_eco = scanner_ecosysteme_territorial(
            mots_cles=mots_cles_ess,
            departement=dep_ess,
            uniquement_ess=ess_only,
            inclure_associations=asso_only,
            limite=25
        )
        if res_eco:
            st.session_state.df_eco_ess = pd.DataFrame(res_eco)
        else:
            st.warning("Aucun acteur trouvé avec ces mots-clés exacts sur ce département. Essayez un mot-clé plus large.")

    if not st.session_state.df_eco_ess.empty:
        df_e = st.session_state.df_eco_ess
        nb_assos = int(df_e["est_association"].sum())
        nb_siae = int(df_e["est_siae"].sum())
        nb_prives = len(df_e) - int(df_e["est_ess"].sum())
        st.write(f"**{len(df_e)} structures actives repérées localement** : `{nb_assos}` associations (RNA), `{nb_siae}` structures d'insertion (SIAE), `{nb_prives}` acteurs hors ESS.")
        cols_e = ["siren", "id_rna", "nom", "commune", "code_postal", "est_ess", "est_siae", "etp_estime", "date_creation"]
        st.dataframe(df_e[cols_e], use_container_width=True)

    st.divider()
    c_pos1, c_pos2 = st.columns(2)
    with c_pos1:
        intensite_besoin = st.slider("Intensité documentée du besoin social / écologique local (1=Flou/Postulat militant, 5=Carence quantifiée INSEE/collectivité)", 1, 5, 4)
    with c_pos2:
        relation_eco = st.slider("Articulation avec les acteurs locaux existants (1=Doublon/Cannibalisation associative, 5=Coopération formalisée & complémentarité)", 1, 5, 4)


# ==============================================================================
# ONGLET 2 : CRASH-TEST DE L'HYBRIDATION EN TROMPE-L'ŒIL (CHANGEMENT D'ÉCHELLE)
# ==============================================================================
with tab2:
    st.subheader("Vérification du Vrai Coût Complet lors du Changement d'Échelle")
    st.markdown(
        "Beaucoup de petites structures ESS semblent équilibrées à petite taille grâce à des **ressources cachées non extensibles** "
        "(locaux prêtés gratuitement par la commune, bénévolat opérationnel, mise à disposition, subventions plafonnées). "
        "Lors du passage à l'échelle financé par la CDC, ces ressources ne doublent pas : vérifions la vraie marge marchande."
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        st.markdown("##### 📊 Économie Apparente & Ambition d'Échelle")
        ca_marchand_actuel = st.number_input("Chiffre d'affaires marchand actuel (hors subventions) (k€)", min_value=0.0, value=285.0, step=10.0)
        ebe_comptable_actuel = st.number_input("Excédent Brut d'Exploitation (EBE) comptable actuel (k€)", value=22.0, step=5.0)
        mult_echelle = st.slider("Objectif de multiplication du CA marchand à horizon 3-5 ans (x)", 1.2, 4.0, 2.0, 0.2)

    with ch2:
        st.markdown("##### 🕵️ Coûts Cachés / Non Extensibles (Hors compte de résultat ou plafonnés)")
        val_locaux_gratuits = st.number_input("Valeur locative annuelle des locaux/équipements mis à disposition gratuitement (k€/an)", min_value=0.0, value=25.0, step=5.0)
        etp_benevoles_prod = st.number_input("Équivalent ETP bénévoles indispensables à la production quotidienne (hors CA gouvernance)", min_value=0.0, value=1.5, step=0.5)
        cout_remplacement_etp = st.number_input("Coût chargé annuel s'il fallait salarier 1 ETP supplémentaire (k€/an)", min_value=22.0, value=34.0, step=2.0)
        elasticite_prix_ess = st.slider("Capacité des bénéficiaires / clients à absorber une hausse de tarif de +10% (1=Impossible/Public précaire, 5=Forte/Clients B2B engagés)", 1, 5, 3)

    cout_cache_total = val_locaux_gratuits + (etp_benevoles_prod * cout_remplacement_etp)
    ebe_economique_complet = ebe_comptable_actuel - cout_cache_total
    taux_hybridation_marchand = round((ca_marchand_actuel / max(1.0, budget_actuel_ke)) * 100, 1)

    # Simulation de l'effet ciseau si l'activité double sans nouvelles subventions proportionnelles
    besoin_cash_echelle = max(0.0, -ebe_economique_complet * (mult_echelle - 1.0))

    kh1, kh2, kh3, kh4 = st.columns(4)
    kh1.metric("Part Marchande Actuelle", f"{taux_hybridation_marchand:.1f} %")
    kh2.metric("Subventions implicites hors bilan", f"{cout_cache_total:.0f} k€/an")
    kh3.metric("EBE en Coût Complet Réel", f"{ebe_economique_complet:+.0f} k€", delta="Effet ciseau au passage à l'échelle !" if ebe_economique_complet < -15 else "Modèle sain", delta_color="inverse" if ebe_economique_complet < -15 else "normal")
    kh4.metric("Surcoût annuel non couvert à cible", f"{besoin_cash_echelle:.0f} k€/an")

    if ebe_economique_complet < -15:
        st.warning(
            f"⚠️ **Alerte Hybridation en trompe-l'œil :** La structure dépend de **{cout_cache_total:.0f} k€/an** d'apports gratuits (locaux/bénévolat). "
            f"Passer à l'échelle (x{mult_echelle}) en salariant et en louant au prix du marché creuserait un déficit additionnel d'environ **{besoin_cash_echelle:.0f} k€/an** "
            "si le tarif ou le modèle opérationnel n'est pas revu avant l'investissement CDC."
        )


# ==============================================================================
# ONGLET 3 : FALAISE BUDGÉTAIRE DES CONVENTIONS & DATATION DES PREUVES
# ==============================================================================
with tab3:
    st.subheader("Calendrier d'Extinction des Ressources ('Falaise Budgétaire') & Fraîcheur des Preuves")
    st.markdown(
        "Dans l'ESS, la solvabilité du marché dépend de la **durée résiduelle ferme** des conventions (CPOM, agréments IAE/ESUS, marchés publics, subventions locales)."
    )

    with st.expander("➕ Ajouter une ligne de ressource / convention / preuve"):
        cc1, cc2, cc3 = st.columns(3)
        f_nom = cc1.text_input("Financeur ou Segment Client", placeholder="Ex: Convention pluriannuelle ARS / Métropole")
        f_nat = cc2.selectbox("Catégorie", ["Recette marchande privée", "Commande publique", "Subvention / Aide réglementée", "Subvention annuelle discrétionnaire"])
        f_mnt = cc3.number_input("Montant annuel (k€)", min_value=1.0, value=50.0, step=5.0)
        cc4, cc5 = st.columns(2)
        f_fin = cc4.date_input("Date de fin de la convention / contrat signé", value=date.today() + timedelta(days=365))
        f_prv = cc5.selectbox("Preuve détenue en Data Room", list(FIABILITE_SOURCE.keys()))
        if st.button("Ajouter au registre") and f_nom:
            st.session_state.conventions_ess.append({
                "Financeur / Client": f_nom, "Nature": f_nat, "Montant_annuel_ke": f_mnt, "Date_fin_engagement": f_fin, "Preuve": f_prv
            })

    lignes_conv = []
    total_ress = 0.0
    securise_12m = 0.0
    securise_24m = 0.0
    somme_poids_pondere = 0.0

    auj = date.today()
    for c in st.session_state.conventions_ess:
        mois_restants = round((c["Date_fin_engagement"] - auj).days / 30.4375, 1)
        fiab = FIABILITE_SOURCE.get(c["Preuve"], 0.5)
        mnt = float(c["Montant_annuel_ke"])
        total_ress += mnt
        somme_poids_pondere += mnt * fiab

        # Une ressource n'est comptée sécurisée que si elle est prouvée (fiab >= 0.65) et couvre l'horizon
        if mois_restants >= 12 and fiab >= 0.65:
            securise_12m += mnt
        if mois_restants >= 24 and fiab >= 0.65:
            securise_24m += mnt

        lignes_conv.append({
            "Ressource / Financeur": c["Financeur / Client"],
            "Nature": c["Nature"],
            "Montant (k€/an)": mnt,
            "Échéance": c["Date_fin_engagement"].strftime("%d/%m/%Y"),
            "Horizon résiduel (mois)": mois_restants,
            "Qualité Preuve": c["Preuve"],
            "Coefficient Preuve": fiab,
            "Risque Falaise": "🟢 Sécurisé (>18m)" if (mois_restants >= 18 and fiab >= 0.65) else ("🟠 Renouvellement proche" if mois_restants >= 9 else "🔴 Falaise < 9 mois / Non signé")
        })

    df_conv = pd.DataFrame(lignes_conv)
    st.dataframe(df_conv, use_container_width=True)

    pct_secu_12 = round((securise_12m / max(1.0, total_ress)) * 100, 1)
    pct_secu_24 = round((securise_24m / max(1.0, total_ress)) * 100, 1)
    qualite_preuve_ess = round(somme_poids_pondere / max(1.0, total_ress), 2)

    kc1, kc2, kc3 = st.columns(3)
    kc1.metric("Ressources sécurisées & prouvées à +12 mois", f"{pct_secu_12} %")
    kc2.metric("Ressources sécurisées & prouvées à +24 mois", f"{pct_secu_24} %")
    kc3.metric("Indice de Preuve Pondéré par les Euros", f"{qualite_preuve_ess * 100:.0f} / 100")


# ==============================================================================
# ONGLET 4 : IMPACT IA "DOUBLE TRANCHANT" POUR PETITES STRUCTURES ESS
# ==============================================================================
with tab4:
    st.subheader("Diagnostic IA spécifique aux modèles de l'ESS")
    st.markdown(
        "L'impact de l'IA dans l'ESS dépend directement de la **nature des tâches réalisées** par les salariés/bénéficiaires "
        "et du **poids de la charge administrative** (montage d'appels à projets, bilans d'impact, suivi social)."
    )

    ci1, ci2 = st.columns(2)
    with ci1:
        part_activite_tertiaire_vendue = st.slider(
            "Part du CA issue de prestations tertiaires/numériques automatisables (saisie, numérisation, routage, secrétariat, centre d'appels, rédaction simple — ex: EA/ESAT/SIAE tertiaire) (%)",
            0, 100, 10
        )
        ancrage_humain_physique = st.slider(
            "Ancrage physique, manuel ou relationnel non substituable (soin, réemploi physique, chantier, alimentation, lien social de proximité) (/5)",
            1, 5, 4
        )
    with ci2:
        gain_admin_aap = st.slider(
            "Utilisation de l'IA pour absorber la charge administrative interne (réponses Appels à Projets, marchés publics, reporting financeurs) (1=Aucune/Épuisement équipe, 5=Outillée & cadrée)",
            1, 5, 3
        )
        vigilance_donnees_publics = st.slider(
            "Protection des données sensibles des publics fragiles / bénéficiaires face au Shadow AI (1=Usage d'outils gratuits sur données sociales/santé, 5=Charte stricte & anonymisation)",
            1, 5, 3
        )

    # Note IA ESS sur 5
    penalite_tertiaire = (part_activite_tertiaire_vendue / 100.0) * 3.0
    note_ia_ess = round(max(1.0, min(5.0, 0.40 * ancrage_humain_physique + 0.35 * gain_admin_aap + 0.25 * vigilance_donnees_publics - penalite_tertiaire + 0.5)), 2)

    if part_activite_tertiaire_vendue >= 40:
        st.error(
            "🚨 **Alerte Disruption IA sur l'activité support d'insertion/handicap :** Plus de 40% des recettes proviennent de prestations tertiaires "
            "fortement internalisées par les donneurs d'ordre grâce à l'IA. Exiger un plan de diversification métier (accompagnement RH / reconversion) avant investissement CDC."
        )
    else:
        st.success(f"Cœur d'activité terrain résilient face à l'IA — Note Résilience & Levier IA ESS : **{note_ia_ess:.2f} / 5**")


# ==============================================================================
# ONGLET 5 : SYNTHÈSE COMITÉ ESS & EXPORT EXCEL
# ==============================================================================
with tab5:
    st.subheader("Notation Globale ESS (Modèle Hybride CDC / Banque des Territoires)")

    # Calcul des 6 piliers spécifiques ESS sur 5
    p1_besoin = round(0.6 * intensite_besoin + 0.4 * relation_eco, 2)
    p2_hybridation = round(max(1.0, min(5.0, 3.5 + (ebe_economique_complet / max(15.0, budget_actuel_ke * 0.08)))), 2)
    p3_visibilite = round(max(1.0, min(5.0, (pct_secu_12 / 22.0) * qualite_preuve_ess + 0.8)), 2)
    p4_tarif_marche = float(elasticite_prix_ess)
    gouvernance_ess = st.slider("Solidité de la Gouvernance ESS & Relais du Dirigeant Fondateur (1=Homme-orchestre isolé + CA passif, 5=Direction binôme + Gouvernance engagée)", 1.0, 5.0, 3.5, 0.5)

    piliers_ess = [
        ("1. Besoin Territorial & Coopération Locale", 0.22, p1_besoin),
        ("2. Vérité des Coûts & Passage à l'Échelle (Hors aides cachées)", 0.23, p2_hybridation),
        ("3. Visibilité pluriannuelle & Anti-Falaise Budgétaire", 0.20, p3_visibilite),
        ("4. Solvabilité Marchande & Capacité Tarifaire", 0.12, p4_tarif_marche),
        ("5. Gouvernance ESS & Pérennité Humaine (Lien RH)", 0.10, gouvernance_ess),
        ("6. Résilience Métier & Soulagement Administratif IA", 0.13, note_ia_ess),
    ]

    lignes_syn_ess = []
    score_ess_100 = 0.0
    for nom_p, pds, note_p in piliers_ess:
        pts = round((note_p / 5.0) * pds * 100, 1)
        score_ess_100 += pts
        lignes_syn_ess.append({
            "Pilier d'Audit ESS": nom_p,
            "Pondération": f"{int(pds * 100)}%",
            "Note Calculée (/5)": note_p,
            "Points Comité (/100)": pts,
        })

    score_ess_100 = round(score_ess_100, 1)
    red_flag_ess = (
        (ebe_economique_complet < -budget_actuel_ke * 0.20)
        or (pct_secu_12 < 30.0)
        or (part_activite_tertiaire_vendue >= 50)
        or (vigilance_donnees_publics == 1)
    )

    if red_flag_ess:
        avis_ess = "🔴 AJOURNEMENT / ACCOMPAGNEMENT PRÉALABLE REQUIS (DLA / Ingénierie avant quasi-fonds propres)"
    elif score_ess_100 >= 74:
        avis_ess = "🟢 AVIS FAVORABLE COMITÉ ESS (Modèle hybride sain & ancrage territorial fort)"
    elif score_ess_100 >= 58:
        avis_ess = "🟠 FAVORABLE SOUS CONDITIONS (Sécurisation conventions / Tranchage du ticket CDC)"
    else:
        avis_ess = "🔴 RISQUE DE DÉFAILLANCE AU PASSAGE À L'ÉCHELLE (Refonte économique nécessaire)"

    k_e1, k_e2, k_e3 = st.columns(3)
    k_e1.metric("Score Global ESS (/100)", f"{score_ess_100:.1f}")
    k_e2.metric("Capacité de Remboursement Titres/Prêt", "Sereine" if ebe_economique_complet >= 0 else "Sous tension hors subventions")
    k_e3.metric("Sécurisation Ressources +12 mois", f"{pct_secu_12}%")

    st.subheader(f"Orientation Comité CDC : {avis_ess}")

    df_syn_ess = pd.DataFrame(lignes_syn_ess)
    cg1, cg2 = st.columns([1, 1.2])
    with cg1:
        fig_ess = go.Figure(go.Scatterpolar(
            r=[r["Note Calculée (/5)"] for r in lignes_syn_ess] + [lignes_syn_ess[0]["Note Calculée (/5)"]],
            theta=[r["Pilier d'Audit ESS"][:22] for r in lignes_syn_ess] + [lignes_syn_ess[0]["Pilier d'Audit ESS"][:22]],
            fill="toself", name="Profil Cible ESS"
        ))
        fig_ess.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 5])), height=360, margin=dict(t=25, b=25))
        st.plotly_chart(fig_ess, use_container_width=True)
    with cg2:
        st.dataframe(df_syn_ess, use_container_width=True)

    recos_ess = [
        f"Coût complet réel : réintégrer {cout_cache_total:.0f} k€/an d'apports gratuits (locaux/bénévolat) dans le Business Plan financier de changement d'échelle.",
        f"Falaise conventionnelle : {100 - pct_secu_12:.1f}% des ressources arrivent à échéance sous 12 mois ou ne sont pas encore signées — conditionner le décaissement CDC au renouvellement des conventions clés.",
        "Gouvernance & RH : vérifier dans l'audit RH l'épuisement des équipes et le relais opérationnel autour du dirigeant/fondateur.",
        "IA & RGPD : encadrer strictement la confidentialité des données des publics accompagnés et outiller la rédaction des appels à projets pour plafonner les frais de siège."
    ]
    for r in recos_ess:
        st.write(f"- {r}")

    excel_ess = generer_classeur_excel_comite(
        titre_rapport=f"AUDIT MODÈLE HYBRIDE, TERRITOIRE & IA (ESS) — {nom_ess}",
        metadonnees={
            "Structure ESS": nom_ess,
            "Statut & Instrument": statut_jur,
            "Date d'audit": date.today().strftime("%d/%m/%Y"),
            "Budget actuel (k€)": budget_actuel_ke,
            "Intervention CDC (k€)": ticket_cdc_ke,
            "Score Global ESS (/100)": score_ess_100,
            "EBE Coût Complet Réel (k€)": ebe_economique_complet,
            "Avis Comité": avis_ess,
        },
        df_synthese=df_syn_ess,
        df_preuves=df_conv,
        df_ecosysteme=st.session_state.df_eco_ess,
        recommandations=recos_ess
    )
    st.download_button(
        label="📥 Télécharger le Dossier Comité ESS (.xlsx)",
        data=excel_ess,
        file_name=f"Audit_CDC_ESS_{nom_ess.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
