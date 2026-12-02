import io
import os
from datetime import date, datetime
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st

try:
    from supabase import Client, create_client
except ImportError:  # pragma: no cover
    Client = None  # type: ignore
    create_client = None  # type: ignore


SEUIL_POSITIF = 65.0

QUESTIONS_ENTRETIEN: List[Dict[str, str]] = [
    {
        "code": "Q-01",
        "theme": "Marché & demande réelle",
        "question": "Quels contrats fermes, récurrences ou engagements clients prouvent la demande au-delà des intentions ?",
    },
    {
        "code": "Q-02",
        "theme": "Concurrence & différenciation",
        "question": "Qu'est-ce qui empêche un concurrent établi ou un nouvel entrant de capter vos clients sur le prix ou l'usage ?",
    },
    {
        "code": "Q-03",
        "theme": "Modèle économique & marges",
        "question": "Comment évoluent vos marges ou votre équilibre financier lorsque le volume d'activité change ?",
    },
    {
        "code": "Q-04",
        "theme": "Exposition & gains IA",
        "question": "Quelles parties de votre offre ou de vos processus sont exposées à l'IA et quels gains ou risques en découle-t-il ?",
    },
    {
        "code": "Q-05",
        "theme": "Preuves & données factuelles",
        "question": "Quelles pièces datées et vérifiables soutiennent vos chiffres clés et vos hypothèses de croissance ?",
    },
    {
        "code": "Q-06",
        "theme": "Concentration & dépendance",
        "question": "Quelle part de votre chiffre d'affaires ou de vos ressources dépend d'un client, d'un marché ou d'un financeur ?",
    },
    {
        "code": "Q-07",
        "theme": "Soutenabilité ESS / Falaise",
        "question": "Si une convention, subvention ou aide arrive à échéance, quel relais financier ou économique est déjà sécurisé ?",
    },
    {
        "code": "Q-08",
        "theme": "Ancrage territorial & utilité",
        "question": "Comment l'activité s'insère-t-elle concrètement dans son bassin d'emploi ou son écosystème local ?",
    },
    {
        "code": "Q-09",
        "theme": "Capacité d'exécution & RH",
        "question": "L'équipe en place a-t-elle les compétences, le temps et l'organisation pour exécuter le plan prévu ?",
    },
    {
        "code": "Q-10",
        "theme": "Gouvernance & pilotage des risques",
        "question": "Quels signaux d'alerte suivez-vous chaque mois et quel est votre plan de repli en cas d'écart ?",
    },
]

MOTS_PRUDENCE: List[str] = [
    "retard",
    "incertain",
    "dépendance",
    "concentration",
    "perte",
    "baisse",
    "attente",
    "risque",
    "falaise",
    "tension",
    "fragile",
    "manque",
    "concurrence",
    "automatis",
    "obsolesc",
]

MOTS_SOLIDITE: List[str] = [
    "signé",
    "ferme",
    "récurrent",
    "contrat",
    "acompte",
    "garanti",
    "sécurisé",
    "ancrage",
    "local",
    "terrain",
    "humain",
    "sur-mesure",
    "marge",
    "rentable",
]


def get_secret_or_env(key: str) -> str:
    """Récupère un secret depuis st.secrets puis depuis les variables d'environnement."""
    try:
        if key in st.secrets and st.secrets[key]:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.environ.get(key, "").strip()


@st.cache_resource
def init_supabase_client() -> Optional[Any]:
    """Initialise le client Supabase si SUPABASE_URL et SUPABASE_KEY sont présents."""
    url = get_secret_or_env("SUPABASE_URL")
    key = get_secret_or_env("SUPABASE_KEY")
    if not url or not key or create_client is None:
        return None
    try:
        return create_client(url, key)
    except Exception:
        return None


def bloc_fiabilite_domaine(
    titre: str,
    sources: str,
    criteres: str,
    modulation: str,
    expanded: bool = True,
) -> None:
    """Affiche les sources, critères d'évaluation et règles de modulation propres à un domaine."""
    with st.expander(f"Fiabilité méthodologique — {titre}", expanded=expanded):
        st.markdown(f"**Sources d'information :** {sources}")
        st.markdown(f"**Critères d'évaluation :** {criteres}")
        st.markdown(f"**Modulation de la note / du curseur :** {modulation}")


def analyser_signaux_questionnaire(dossier: Dict[str, Any]) -> Dict[str, Any]:
    """Détecte de manière transparente les signaux de prudence et de solidité dans Q-01 à Q-10."""
    entretiens: Dict[str, str] = dossier.get("entretiens") or {}
    signaux_detail: List[Dict[str, str]] = []
    nb_prudence = 0
    nb_solidite = 0
    nb_vides = 0

    for q in QUESTIONS_ENTRETIEN:
        code = q["code"]
        theme = q["theme"]
        texte = str(entretiens.get(code) or "").strip()
        if not texte:
            nb_vides += 1
            continue

        texte_low = texte.lower()
        prudences_trouvees = [m for m in MOTS_PRUDENCE if m in texte_low]
        solidites_trouvees = [m for m in MOTS_SOLIDITE if m in texte_low]

        if prudences_trouvees:
            nb_prudence += len(prudences_trouvees)
        if solidites_trouvees:
            nb_solidite += len(solidites_trouvees)

        if prudences_trouvees and solidites_trouvees:
            orientation = "Mixte (prudence & solidité)"
        elif prudences_trouvees:
            orientation = "Signal de prudence"
        elif solidites_trouvees:
            orientation = "Signal de solidité"
        else:
            orientation = "Note factuelle sans mot-clé d'alerte"

        signaux_detail.append({
            "code": code,
            "theme": theme,
            "orientation": orientation,
            "indices_prudence": ", ".join(prudences_trouvees) if prudences_trouvees else "—",
            "indices_solidite": ", ".join(solidites_trouvees) if solidites_trouvees else "—",
        })

    return {
        "signaux_detail": signaux_detail,
        "nb_prudence": nb_prudence,
        "nb_solidite": nb_solidite,
        "nb_vides": nb_vides,
    }


def suggerer_pourcentages_initiaux(dossier: Dict[str, Any]) -> Dict[str, Any]:
    """Calcule une suggestion initiale de décote CA (%) et d'exposition IA (%) et détaille la construction."""
    typo = str(dossier.get("typologie", "PME")).upper().strip()
    naf = str(dossier.get("code_naf", "")).upper().strip()
    entretiens: Dict[str, str] = dossier.get("entretiens") or {}
    analyse_q = analyser_signaux_questionnaire(dossier)

    base_decote = 10.0 if typo == "PME" else 8.0
    base_ia = 10.0

    delta_naf_decote = 0.0
    delta_naf_ia = 0.0
    prefix_naf = "".join(ch for ch in naf if ch.isdigit())[:2]
    if prefix_naf in {"58", "62", "63", "70", "72", "73", "85"}:
        delta_naf_ia += 8.0
    elif prefix_naf in {"45", "46", "47", "55", "56", "86", "87", "88"}:
        delta_naf_ia += 2.0
        delta_naf_decote += 2.0

    texte_q = " ".join(str(v) for v in entretiens.values()).lower()
    texte_q04 = str(entretiens.get("Q-04") or "").lower()

    delta_q_decote = 0.0
    if analyse_q["nb_prudence"] > 0:
        delta_q_decote += min(8.0, float(analyse_q["nb_prudence"]) * 2.5)
    if analyse_q["nb_solidite"] > 0:
        delta_q_decote -= min(4.0, float(analyse_q["nb_solidite"]) * 1.5)

    delta_q_ia = 0.0
    if any(m in texte_q04 or m in texte_q for m in ["automatis", "ia", "intelligence artificielle", "obsolesc", "copier"]):
        delta_q_ia += 4.0
    if any(m in texte_q04 or m in texte_q for m in ["terrain", "humain", "présentiel", "sur-mesure"]):
        delta_q_ia -= 2.0

    delta_preuves_decote = 0.0
    if not bool(dossier.get("preuves_validees", True)):
        delta_preuves_decote += 5.0
    if typo == "ESS" and bool(dossier.get("falaise_budgetaire_active", False)):
        delta_preuves_decote += 5.0

    decote_suggeree = round(max(0.0, min(40.0, base_decote + delta_naf_decote + delta_q_decote + delta_preuves_decote)), 1)
    ia_suggeree = round(max(0.0, min(40.0, base_ia + delta_naf_ia + delta_q_ia)), 1)

    return {
        "decote_ca_suggeree": decote_suggeree,
        "stress_ia_suggere": ia_suggeree,
        "decomposition_decote": (
            f"Base {typo} ({base_decote:.0f} %) + NAF ({delta_naf_decote:+.0f} %) "
            f"+ Questionnaire Q-01..Q-10 ({delta_q_decote:+.1f} %) + Preuves/ESS ({delta_preuves_decote:+.0f} %) "
            f"= {decote_suggeree:.1f} %"
        ),
        "decomposition_ia": (
            f"Base ({base_ia:.0f} %) + NAF ({delta_naf_ia:+.0f} %) "
            f"+ Questionnaire Q-04/entretien ({delta_q_ia:+.1f} %) = {ia_suggeree:.1f} %"
        ),
        "analyse_q": analyse_q,
    }


def texte_par_defaut_curseur(
    nom_curseur: str,
    valeur_actuelle: float,
    valeur_suggeree: float,
    dossier: Dict[str, Any],
) -> str:
    """Propose un texte explicatif initial modifiable par l'auditeur."""
    ecart = round(valeur_actuelle - valeur_suggeree, 1)
    naf = dossier.get("code_naf", "N/A")
    typo = dossier.get("typologie", "PME")
    if abs(ecart) < 0.05:
        return (
            f"Retenu à {valeur_actuelle:.0f} %, en ligne avec la suggestion initiale ({valeur_suggeree:.0f} %) "
            f"issue du profil {typo} (NAF {naf}), des signaux du questionnaire et des pièces du dossier."
        )
    if ecart > 0:
        return (
            f"Porté à {valeur_actuelle:.0f} % (+{ecart:.0f} pt par rapport à la suggestion initiale de "
            f"{valeur_suggeree:.0f} %) pour refléter une prudence accrue sur {nom_curseur} face aux constats du dossier."
        )
    return (
        f"Modéré à {valeur_actuelle:.0f} % ({ecart:.0f} pt par rapport à la suggestion initiale de "
        f"{valeur_suggeree:.0f} %) au vu des éléments rassurants et vérifiés sur {nom_curseur}."
    )


def default_dossiers() -> List[Dict[str, Any]]:
    """Fournit deux dossiers exemples complets pour tester immédiatement."""
    return [
        {
            "id": "demo-pme-01",
            "nom_cible": "Atelier Armor Ingénierie SAS",
            "typologie": "PME",
            "code_postal": "35000",
            "code_naf": "71.12B",
            "montant_ke": 1200.0,
            "score_brut": 76.0,
            "decote_ca_pct": 12.0,
            "stress_ia_pct": 10.0,
            "justif_decote_ca": "Décote prudente de 12 % retenue malgré un bon carnet de commandes initial, afin de tester la sensibilité du plan d'activité.",
            "justif_stress_ia": "Exposition IA modérée à 10 % : l'IA aide à la rédaction technique mais l'ingénierie terrain reste centrale.",
            "falaise_budgetaire_active": False,
            "nb_alertes_bloquantes": 0,
            "nb_points_mineurs": 1,
            "preuves_validees": True,
            "preuve_date": str(date.today()),
            "preuve_description": "Comptes certifiés N-1 et carnet de commandes signé sur 12 mois.",
            "resume_marche_ia": (
                "Positionnement technique spécialisé sur un marché local porteur ; la décote prudente de "
                "12 % sur le chiffre d'affaires et l'impact IA de 10 % restent maîtrisés grâce à des "
                "prestations d'ingénierie terrain peu automatisables."
            ),
            "resume_preuves_entretien": (
                "Les pièces financières et contractuelles sont datées et concordent avec les réponses "
                "du dirigeant lors de l'entretien, hormis un point mineur sur le délai de recrutement "
                "d'un chef de projet."
            ),
            "condition_suite": (
                "Vérifier l'embauche prévue au premier semestre et suivre trimestriellement la marge brute."
            ),
            "entretiens": {
                "Q-01": "Commandes fermes signées couvrant 65 % du prévisionnel annuel.",
                "Q-04": "L'IA accélère la rédaction des notes techniques sur-mesure mais ne remplace pas la visite terrain.",
            },
        },
        {
            "id": "demo-ess-02",
            "nom_cible": "Association Réemploi & Territoires",
            "typologie": "ESS",
            "code_postal": "35410",
            "code_naf": "88.99B",
            "montant_ke": 180.0,
            "score_brut": 68.0,
            "decote_ca_pct": 8.0,
            "stress_ia_pct": 6.0,
            "justif_decote_ca": "Décote de 8 % sur l'activité propre, complétée par la vigilance sur l'échéance de convention.",
            "justif_stress_ia": "Exposition IA limitée à 6 % sur une activité logistique et d'accompagnement local.",
            "falaise_budgetaire_active": True,
            "nb_alertes_bloquantes": 1,
            "nb_points_mineurs": 1,
            "preuves_validees": True,
            "preuve_date": str(date.today()),
            "preuve_description": "Convention pluriannuelle en cours d'échéance sous 9 mois et budget prévisionnel.",
            "resume_marche_ia": (
                "Fort ancrage local et utilité sociale reconnue sur le territoire, mais une convention "
                "publique arrive à échéance dans 9 mois avec un relais financier partiellement non sécurisé."
            ),
            "resume_preuves_entretien": (
                "Le budget et la convention sont fournis et datés ; l'entretien confirme une négociation "
                "en cours sans accord écrit définitif à ce jour."
            ),
            "condition_suite": (
                "Obtenir la confirmation écrite du renouvellement ou un plan de relais chiffré avant "
                "validation définitive."
            ),
            "entretiens": {
                "Q-07": "Renouvellement de convention en attente, risque de falaise si retard.",
                "Q-08": "Fort ancrage local et utilité sociale reconnue sur le territoire.",
            },
        },
    ]


def calculer_score_ajuste(dossier: Dict[str, Any]) -> float:
    """Calcule un score ajusté sur 100 à partir du score brut, des décotes et des alertes."""
    score_brut = float(dossier.get("score_brut", 70.0))
    decote_ca = float(dossier.get("decote_ca_pct", 0.0))
    stress_ia = float(dossier.get("stress_ia_pct", 0.0))
    nb_bloquantes = int(dossier.get("nb_alertes_bloquantes", 0))
    nb_mineurs = int(dossier.get("nb_points_mineurs", 0))

    penalite_decote = min(15.0, decote_ca * 0.4)
    penalite_ia = min(15.0, stress_ia * 0.4)
    penalite_alertes = nb_bloquantes * 12.0 + nb_mineurs * 2.5

    score_ajuste = score_brut - penalite_decote - penalite_ia - penalite_alertes
    return round(max(0.0, min(100.0, score_ajuste)), 1)


def evaluer_dossier_complet(dossier: Dict[str, Any]) -> Dict[str, Any]:
    """Évalue le seuil à 65/100, la conditionnalité, les risques, recos et conséquences."""
    typologie = str(dossier.get("typologie", "PME")).upper().strip()
    nom_cible = str(dossier.get("nom_cible", "Dossier sans nom")).strip()
    score_ajuste = calculer_score_ajuste(dossier)
    ecart_seuil = round(score_ajuste - SEUIL_POSITIF, 1)

    nb_bloquantes = int(dossier.get("nb_alertes_bloquantes", 0))
    nb_mineurs = int(dossier.get("nb_points_mineurs", 0))
    preuves_validees = bool(dossier.get("preuves_validees", True))
    stress_ia_pct = float(dossier.get("stress_ia_pct", 0.0))
    decote_ca_pct = float(dossier.get("decote_ca_pct", 0.0))
    falaise_ess = bool(dossier.get("falaise_budgetaire_active", False))

    justif_decote = str(dossier.get("justif_decote_ca", "")).strip()
    justif_ia = str(dossier.get("justif_stress_ia", "")).strip()
    analyse_q = analyser_signaux_questionnaire(dossier)

    if typologie == "ESS":
        condition_typologie_ok = not falaise_ess
    else:
        condition_typologie_ok = decote_ca_pct <= 20.0

    risque_ia_eleve = stress_ia_pct >= 20.0

    score_ok = score_ajuste >= SEUIL_POSITIF
    sans_blocage = nb_bloquantes == 0
    conditions_ok = sans_blocage and preuves_validees and condition_typologie_ok

    if score_ok and conditions_ok and nb_mineurs == 0:
        statut = "Positif"
        niveau = "success"
    elif score_ok and conditions_ok and nb_mineurs > 0:
        statut = "Positif sous condition"
        niveau = "warning"
    elif score_ajuste >= 45.0:
        statut = "Vigilance / Non positif"
        niveau = "warning"
    else:
        statut = "Défavorable"
        niveau = "error"

    conditions_liste: List[Dict[str, Any]] = [
        {
            "libelle": f"Score ajusté supérieur ou égal à {SEUIL_POSITIF:.0f}/100",
            "validee": score_ok,
            "detail": f"{score_ajuste:.1f}/100 ({ecart_seuil:+.1f} pt vs seuil)",
        },
        {
            "libelle": "Absence d'alerte bloquante",
            "validee": sans_blocage,
            "detail": "Aucune alerte bloquante" if sans_blocage else f"{nb_bloquantes} alerte(s) bloquante(s)",
        },
        {
            "libelle": "Preuves datées et cohérence d'entretien validées",
            "validee": preuves_validees,
            "detail": "Socle probant validé" if preuves_validees else "Preuves ou cohérence à compléter",
        },
        {
            "libelle": (
                "Absence de falaise budgétaire ESS non couverte"
                if typologie == "ESS"
                else "Décote d'activité PME maîtrisée (inférieure ou égale à 20 %)"
            ),
            "validee": condition_typologie_ok,
            "detail": (
                "Soutenabilité vérifiée"
                if condition_typologie_ok
                else ("Falaise budgétaire ESS détectée" if typologie == "ESS" else f"Décote CA élevée ({decote_ca_pct:.0f} %)")
            ),
        },
    ]

    zones_risques: List[Dict[str, str]] = []
    recommandations: List[Dict[str, str]] = []

    if not score_ok:
        zones_risques.append({
            "zone": "Niveau global du dossier",
            "gravite": "Élevé",
            "constat": (
                f"Score ajusté de {score_ajuste:.1f}/100, inférieur au seuil positif de "
                f"{SEUIL_POSITIF:.0f}/100 ({ecart_seuil:+.1f} point)."
            ),
        })
        recommandations.append({
            "type": "Consolidation globale",
            "action": f"Renforcer les éléments clés du dossier pour atteindre au moins {SEUIL_POSITIF:.0f}/100.",
            "court_terme": "Persistance de fragilités opérationnelles ou financières sur l'activité courante.",
            "comite": "Le dossier reste sous le seuil positif et ne peut pas recevoir un avis pleinement positif.",
        })

    if not condition_typologie_ok:
        if typologie == "ESS":
            zones_risques.append({
                "zone": "Modèle économique & falaise budgétaire ESS",
                "gravite": "Élevé",
                "constat": "Échéance de financement ou dépendance à une aide/convention non sécurisée à court terme.",
            })
            recommandations.append({
                "type": "Condition préalable ESS",
                "action": "Sécuriser les renouvellements de financements ou formaliser un plan de relais chiffré.",
                "court_terme": "Risque de tension de trésorerie ou de contraction d'activité à l'échéance des financements.",
                "comite": "Blocage du statut Positif ; maintien en Vigilance ou conditionnement strict de l'engagement.",
            })
        else:
            zones_risques.append({
                "zone": "Marché, concurrence & hypothèses PME",
                "gravite": "Élevé",
                "constat": (
                    f"Décote d'activité de {decote_ca_pct:.0f} % reflétant une sensibilité commerciale ou concurrentielle."
                    + (f" ({justif_decote})" if justif_decote else "")
                ),
            })
            recommandations.append({
                "type": "Condition préalable PME",
                "action": "Vérifier les engagements clients, la tenue des marges et les leviers face à la concurrence.",
                "court_terme": "Risque d'écart entre chiffre d'affaires prévu et réalisé avec tension sur la trésorerie.",
                "comite": "Refus ou ajournement du statut Positif, révision du dimensionnement ou demande de pièces complémentaires.",
            })

    if risque_ia_eleve:
        zones_risques.append({
            "zone": "Exposition & impact IA",
            "gravite": "Élevé",
            "constat": (
                f"Niveau de stress IA de {stress_ia_pct:.0f} % impactant l'offre, les tarifs ou les processus."
                + (f" ({justif_ia})" if justif_ia else "")
            ),
        })
        recommandations.append({
            "type": "Plan d'adaptation IA",
            "action": "Préciser la stratégie de défense de valeur, les gains attendus et le budget d'adaptation IA.",
            "court_terme": "Risque de compression des marges ou de perte d'attractivité face à des solutions automatisées.",
            "comite": "Inscription d'une réserve ou d'une condition préalable avant validation définitive.",
        })

    if not preuves_validees:
        zones_risques.append({
            "zone": "Fiabilité des preuves & cohérence d'entretien",
            "gravite": "Élevé",
            "constat": "Pièces justificatives datées manquantes ou écarts non levés avec les déclarations d'entretien.",
        })
        recommandations.append({
            "type": "Vérification probatoire",
            "action": "Fournir des pièces datées probantes et lever les écarts constatés lors de l'entretien.",
            "court_terme": "Absence de validation objective des hypothèses financières, commerciales ou d'impact.",
            "comite": "Ajournement de l'avis en comité tant que le socle probant n'est pas consolidé.",
        })

    if nb_mineurs > 0:
        if not zones_risques:
            zones_risques.append({
                "zone": "Points de vigilance secondaires",
                "gravite": "Modéré",
                "constat": f"{nb_mineurs} point(s) mineur(s) relevé(s) sans bloquer le seuil de {SEUIL_POSITIF:.0f}/100.",
            })
        recommandations.append({
            "type": "Encadrement & suivi",
            "action": f"Mettre en place un suivi ciblé sur les {nb_mineurs} point(s) mineur(s) identifié(s).",
            "court_terme": "Risque de dérive progressive sur un point secondaire en l'absence de suivi.",
            "comite": "Statut ramené à Positif sous condition ou assorti d'un point d'étape de suivi.",
        })

    if not zones_risques:
        zones_risques.append({
            "zone": "Synthèse des risques",
            "gravite": "Faible",
            "constat": f"Aucune alerte bloquante ni zone de risque critique au-dessus du seuil de {SEUIL_POSITIF:.0f}/100.",
        })
        recommandations.append({
            "type": "Suivi courant",
            "action": "Maintenir le suivi régulier des indicateurs clés et vérifier la tenue des engagements.",
            "court_terme": "Pas d'alerte immédiate dès lors que l'exécution reste conforme au plan.",
            "comite": "Maintien d'un avis positif sous réserve du respect des engagements retenus.",
        })

    risques_prose = " ; ".join(
        f"{r['zone']} (gravité : {r['gravite'].lower()}) : {r['constat']}" for r in zones_risques
    )
    recos_prose = " ; ".join(
        f"{rec['type']} — {rec['action']} (à court terme si non suivi : {rec['court_terme']} ; en comité si non suivi : {rec['comite']})"
        for rec in recommandations
    )

    detail_curseurs = (
        f"Décote d'activité retenue : {decote_ca_pct:.0f} %"
        + (f" ({justif_decote})" if justif_decote else "")
        + f" ; Exposition IA retenue : {stress_ia_pct:.0f} %"
        + (f" ({justif_ia})" if justif_ia else "")
        + "."
    )

    signaux_resume = (
        f"L'analyse des réponses d'entretien (Q-01 à Q-10) relève {analyse_q['nb_prudence']} indice(s) de prudence "
        f"et {analyse_q['nb_solidite']} indice(s) de solidité."
    )

    resume_marche = str(dossier.get("resume_marche_ia", "")).strip() or (
        f"L'analyse {typologie} intègre les réglages suivants : {detail_curseurs}"
    )
    resume_preuves = str(dossier.get("resume_preuves_entretien", "")).strip() or (
        f"Pièce de référence datée du {dossier.get('preuve_date', 'N/A')} : {dossier.get('preuve_description', 'Non renseignée')}. "
        f"{signaux_resume} {detail_curseurs}"
    )
    condition_suite = str(dossier.get("condition_suite", "")).strip() or (
        "Conduire les actions recommandées et vérifier leur exécution lors du prochain point d'étape."
    )

    note_synthese = (
        f"1. Verdict et position face au seuil positif ({SEUIL_POSITIF:.0f}/100)\n"
        f"Pour {nom_cible} ({typologie}), le score ajusté s'établit à {score_ajuste:.1f}/100, "
        f"soit {ecart_seuil:+.1f} point par rapport au seuil positif de {SEUIL_POSITIF:.0f}/100. "
        f"Le statut retenu est « {statut} ».\n\n"
        f"2. Lecture du marché, du territoire et de l'exposition IA\n"
        f"{resume_marche} {detail_curseurs}\n\n"
        f"3. Preuves, entretien et zones de risques\n"
        f"{resume_preuves} {signaux_resume} Sur le plan des risques, l'analyse met en évidence : {risques_prose}.\n\n"
        f"4. Recommandations, conséquences en cas de non-suivi et suite\n"
        f"{recos_prose} Prochaine étape : {condition_suite}"
    )

    return {
        "score_ajuste": score_ajuste,
        "ecart_seuil": ecart_seuil,
        "statut": statut,
        "niveau": niveau,
        "conditions_liste": conditions_liste,
        "zones_risques": zones_risques,
        "recommandations": recommandations,
        "note_synthese": note_synthese,
        "analyse_q": analyse_q,
    }


def load_dossiers_from_supabase(client: Any) -> Optional[List[Dict[str, Any]]]:
    """Tente de charger les dossiers depuis Supabase si la table est disponible."""
    if client is None:
        return None
    try:
        resp = client.table("market_audits").select("*").execute()
        rows = getattr(resp, "data", None)
        if not rows:
            return None
        dossiers: List[Dict[str, Any]] = []
        for r in rows:
            dossiers.append({
                "id": str(r.get("id", f"sb-{len(dossiers)+1}")),
                "nom_cible": r.get("nom_cible") or r.get("title") or "Dossier Supabase",
                "typologie": (r.get("typologie") or "PME").upper(),
                "code_postal": str(r.get("code_postal") or "35000"),
                "code_naf": str(r.get("code_naf") or "62.02A"),
                "montant_ke": float(r.get("montant_ke") or 500.0),
                "score_brut": float(r.get("score_brut") or 70.0),
                "decote_ca_pct": float(r.get("decote_ca_pct") or 10.0),
                "stress_ia_pct": float(r.get("stress_ia_pct") or 10.0),
                "justif_decote_ca": str(r.get("justif_decote_ca") or ""),
                "justif_stress_ia": str(r.get("justif_stress_ia") or ""),
                "falaise_budgetaire_active": bool(r.get("falaise_budgetaire_active", False)),
                "nb_alertes_bloquantes": int(r.get("nb_alertes_bloquantes") or 0),
                "nb_points_mineurs": int(r.get("nb_points_mineurs") or 0),
                "preuves_validees": bool(r.get("preuves_validees", True)),
                "preuve_date": str(r.get("preuve_date") or date.today()),
                "preuve_description": str(r.get("preuve_description") or ""),
                "resume_marche_ia": str(r.get("resume_marche_ia") or ""),
                "resume_preuves_entretien": str(r.get("resume_preuves_entretien") or ""),
                "condition_suite": str(r.get("condition_suite") or ""),
                "entretiens": r.get("entretiens") if isinstance(r.get("entretiens"), dict) else {},
            })
        return dossiers
    except Exception:
        return None


def save_dossier_to_supabase(client: Any, dossier: Dict[str, Any], bilan: Dict[str, Any]) -> bool:
    """Enregistre l'évaluation du dossier dans Supabase si la connexion est active."""
    if client is None:
        return False
    payload = {
        "nom_cible": dossier["nom_cible"],
        "typologie": dossier["typologie"],
        "code_postal": dossier["code_postal"],
        "code_naf": dossier["code_naf"],
        "montant_ke": dossier["montant_ke"],
        "score_brut": dossier["score_brut"],
        "score_ajuste": bilan["score_ajuste"],
        "statut_evaluation": bilan["statut"],
        "decote_ca_pct": dossier["decote_ca_pct"],
        "stress_ia_pct": dossier["stress_ia_pct"],
        "justif_decote_ca": dossier.get("justif_decote_ca", ""),
        "justif_stress_ia": dossier.get("justif_stress_ia", ""),
        "falaise_budgetaire_active": bool(dossier.get("falaise_budgetaire_active", False)),
        "nb_alertes_bloquantes": dossier["nb_alertes_bloquantes"],
        "nb_points_mineurs": dossier["nb_points_mineurs"],
        "preuves_validees": dossier["preuves_validees"],
        "preuve_date": dossier["preuve_date"],
        "preuve_description": dossier["preuve_description"],
        "note_synthese": bilan["note_synthese"],
        "updated_at": datetime.utcnow().isoformat(),
    }
    try:
        client.table("market_audits").upsert(payload).execute()
        return True
    except Exception:
        return False


def build_excel_export(dossier: Dict[str, Any], bilan: Dict[str, Any]) -> bytes:
    """Génère un classeur Excel (.xlsx) contenant la synthèse, les risques, les recos et la note."""
    output = io.BytesIO()
    df_synthese = pd.DataFrame([{
        "Dossier": dossier["nom_cible"],
        "Typologie": dossier["typologie"],
        "Score ajusté (/100)": bilan["score_ajuste"],
        "Seuil positif (/100)": SEUIL_POSITIF,
        "Écart au seuil": bilan["ecart_seuil"],
        "Statut": bilan["statut"],
        "Décote CA (%)": dossier["decote_ca_pct"],
        "Justification décote CA": dossier.get("justif_decote_ca", ""),
        "Stress IA (%)": dossier["stress_ia_pct"],
        "Justification stress IA": dossier.get("justif_stress_ia", ""),
        "Indices prudence Q-01..Q-10": bilan["analyse_q"]["nb_prudence"],
        "Indices solidité Q-01..Q-10": bilan["analyse_q"]["nb_solidite"],
        "Alertes bloquantes": dossier["nb_alertes_bloquantes"],
        "Points mineurs": dossier["nb_points_mineurs"],
    }])
    df_signaux = pd.DataFrame(bilan["analyse_q"]["signaux_detail"])
    df_risques = pd.DataFrame(bilan["zones_risques"])
    df_recos = pd.DataFrame(bilan["recommandations"])
    df_note = pd.DataFrame([{"Note de synthèse rédigée": bilan["note_synthese"]}])

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_synthese.to_excel(writer, sheet_name="Synthese_Score", index=False)
        if not df_signaux.empty:
            df_signaux.to_excel(writer, sheet_name="Signaux_Entretien", index=False)
        df_risques.to_excel(writer, sheet_name="Zones_de_Risques", index=False)
        df_recos.to_excel(writer, sheet_name="Recommandations", index=False)
        df_note.to_excel(writer, sheet_name="Note_Redigee", index=False)
    output.seek(0)
    return output.getvalue()


def ensure_session_state() -> None:
    """Initialise l'état de session avec des dossiers exemples prêts à tester."""
    if "dossiers" not in st.session_state:
        sb = init_supabase_client()
        loaded = load_dossiers_from_supabase(sb)
        st.session_state.dossiers = loaded if loaded else default_dossiers()
    if "active_dossier_id" not in st.session_state and st.session_state.dossiers:
        st.session_state.active_dossier_id = st.session_state.dossiers[0]["id"]


def get_active_dossier() -> Dict[str, Any]:
    """Retourne le dossier actuellement sélectionné."""
    dossiers: List[Dict[str, Any]] = st.session_state.dossiers
    active_id = st.session_state.get("active_dossier_id")
    for d in dossiers:
        if d["id"] == active_id:
            return d
    return dossiers[0]


def render_sidebar() -> str:
    """Affiche la barre latérale avec l'état Supabase, le sélecteur de dossier et la navigation."""
    sb = init_supabase_client()
    st.sidebar.title("Market & AI Audit")

    if sb is not None:
        st.sidebar.success("Connecté à Supabase Cloud")
    else:
        st.sidebar.info("Mode Démo Local actif (dossiers exemples chargés)")

    dossiers: List[Dict[str, Any]] = st.session_state.dossiers
    labels = {d["id"]: f"{d['nom_cible']} ({d['typologie']})" for d in dossiers}
    selected_id = st.sidebar.selectbox(
        "Dossier actif",
        options=[d["id"] for d in dossiers],
        format_func=lambda k: labels.get(k, k),
        index=next((i for i, d in enumerate(dossiers) if d["id"] == st.session_state.active_dossier_id), 0),
    )
    st.session_state.active_dossier_id = selected_id

    vue = st.sidebar.radio(
        "Navigation",
        options=[
            "Audit Marché & IA (Dossier actif)",
            "Questionnaire Dirigeant (Dossier actif)",
            "Dossiers & Nouvelle mission",
        ],
    )

    with st.sidebar.expander("➕ Nouvelle mission rapide", expanded=False):
        with st.form("form_nouvelle_mission"):
            nom = st.text_input("Nom de la structure cible", placeholder="Ex. Société Atlantique SAS")
            typo = st.selectbox("Typologie", options=["PME", "ESS"])
            cp = st.text_input("Code postal", value="35000")
            naf = st.text_input("Code NAF", value="62.02A" if typo == "PME" else "88.99B")
            montant = st.number_input("Montant de l'opération (k€)", min_value=10.0, value=500.0, step=10.0)
            submitted = st.form_submit_button("Créer le dossier")
            if submitted and nom.strip():
                new_id = f"dossier-{len(dossiers) + 1}-{int(datetime.utcnow().timestamp())}"
                temp_d = {
                    "id": new_id,
                    "nom_cible": nom.strip(),
                    "typologie": typo,
                    "code_postal": cp.strip() or "35000",
                    "code_naf": naf.strip() or "62.02A",
                    "montant_ke": float(montant),
                    "score_brut": 72.0,
                    "preuves_validees": True,
                    "falaise_budgetaire_active": False,
                    "entretiens": {},
                }
                sug = suggerer_pourcentages_initiaux(temp_d)
                temp_d["decote_ca_pct"] = sug["decote_ca_suggeree"]
                temp_d["stress_ia_pct"] = sug["stress_ia_suggere"]
                temp_d["justif_decote_ca"] = texte_par_defaut_curseur(
                    "la décote d'activité", temp_d["decote_ca_pct"], sug["decote_ca_suggeree"], temp_d
                )
                temp_d["justif_stress_ia"] = texte_par_defaut_curseur(
                    "l'exposition IA", temp_d["stress_ia_pct"], sug["stress_ia_suggere"], temp_d
                )
                temp_d.update({
                    "nb_alertes_bloquantes": 0,
                    "nb_points_mineurs": 1,
                    "preuve_date": str(date.today()),
                    "preuve_description": "Première pièce enregistrée lors de la création du dossier.",
                    "resume_marche_ia": "",
                    "resume_preuves_entretien": "",
                    "condition_suite": "",
                })
                st.session_state.dossiers.append(temp_d)
                st.session_state.active_dossier_id = new_id
                st.rerun()

    return vue


def render_vue_questionnaire(dossier: Dict[str, Any]) -> None:
    """Affiche le questionnaire dirigeant (Q-01 à Q-10) et les signaux détectés en temps réel."""
    st.title(f"Questionnaire Dirigeant — {dossier['nom_cible']}")
    bloc_fiabilite_domaine(
        titre="Entretien dirigeant (Q-01 à Q-10)",
        sources="Entretien structuré avec le dirigeant ou le responsable de la structure, mis en regard des données du dossier et des pièces recueillies.",
        criteres="Précision des faits déclarés, réalisme des engagements commerciaux ou financiers, et cohérence avec les réponses voisines.",
        modulation="Les réponses alimentent la suggestion initiale de pourcentage (prudence si retard/incertitude/concentration ; modération si récurrence/contrats/ancrage local), mais ne remplacent jamais les preuves datées ; l'auditeur garde la main sur les réglages finaux.",
        expanded=True,
    )

    reponses = dict(dossier.get("entretiens") or {})
    for q in QUESTIONS_ENTRETIEN:
        code = q["code"]
        st.markdown(f"**{code} — {q['theme']}**")
        reponses[code] = st.text_area(
            q["question"],
            value=reponses.get(code, ""),
            key=f"q_{dossier['id']}_{code}",
            height=75,
        )

    dossier_temp = dict(dossier)
    dossier_temp["entretiens"] = reponses
    analyse_q = analyser_signaux_questionnaire(dossier_temp)

    st.divider()
    st.subheader("Signaux détectés dans les réponses (lecture transparente)")
    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric("Indices de prudence", str(analyse_q["nb_prudence"]))
    with m2:
        st.metric("Indices de solidité", str(analyse_q["nb_solidite"]))
    with m3:
        st.metric("Questions non renseignées", str(analyse_q["nb_vides"]))

    if analyse_q["signaux_detail"]:
        st.dataframe(pd.DataFrame(analyse_q["signaux_detail"]), use_container_width=True)
    else:
        st.info("Aucune réponse saisie pour le moment.")

    if st.button("Enregistrer les notes d'entretien"):
        dossier["entretiens"] = reponses
        st.success("Notes d'entretien enregistrées sur le dossier actif.")


def render_vue_dossiers() -> None:
    """Affiche le tableau récapitulatif des dossiers et leur position face au seuil de 65/100."""
    st.title("Portefeuille des dossiers d'audit")
    bloc_fiabilite_domaine(
        titre="Portefeuille et seuil de référence (65 / 100)",
        sources="Données de base des dossiers (typologie, code NAF, montant), réglages d'audit et évaluations enregistrées.",
        criteres="Score ajusté sur 100, écart au seuil de 65/100 et respect des conditions cumulatives de statut.",
        modulation="Le tableau reflète les réglages et arbitrages propres à chaque dossier ; un score supérieur ou égal à 65/100 n'emporte pas un statut « Positif » plein si une condition bloquante reste ouverte.",
        expanded=True,
    )

    rows = []
    for d in st.session_state.dossiers:
        bilan = evaluer_dossier_complet(d)
        rows.append({
            "Dossier": d["nom_cible"],
            "Typologie": d["typologie"],
            "Code NAF": d["code_naf"],
            "Score ajusté (/100)": bilan["score_ajuste"],
            "Seuil positif": SEUIL_POSITIF,
            "Écart vs 65": bilan["ecart_seuil"],
            "Statut": bilan["statut"],
            "Décote CA (%)": d["decote_ca_pct"],
            "Stress IA (%)": d["stress_ia_pct"],
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)


def render_vue_audit(dossier: Dict[str, Any]) -> None:
    """Affiche les 5 domaines d'audit avec sources, critères, signaux Q-01..Q-10, modulation libre et synthèse."""
    typo = dossier["typologie"]
    suggestions = suggerer_pourcentages_initiaux(dossier)
    analyse_q = suggestions["analyse_q"]

    st.title(f"Audit Marché & IA — {dossier['nom_cible']} ({typo})")
    st.caption(
        f"Code postal : {dossier['code_postal']} • Code NAF : {dossier['code_naf']} • "
        f"Opération : {dossier['montant_ke']:.0f} k€ • "
        f"Suggestions auto : décote CA {suggestions['decote_ca_suggeree']:.0f} %, stress IA {suggestions['stress_ia_suggere']:.0f} %"
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "1. Marché / Territoire",
        "2. Preuves & Décote CA",
        "3. Exposition IA & Falaise",
        "4. Alertes & Arbitrage",
        "5. Synthèse, Risques & Note",
    ])

    with tab1:
        bloc_fiabilite_domaine(
            titre="1. Marché ou territoire",
            sources="Repères sectoriels liés au code NAF et données statistiques/territoriales (INSEE, DARES, DREES, Céreq, France Compétences ou benchmarks sectoriels), croisés avec la typologie (PME ou ESS) et l'entretien (Q-01, Q-02, Q-08).",
            criteres="Réalité de la demande sur la zone, intensité concurrentielle, barrières à l'entrée (agréments, normes, modèles) et cohérence de la trajectoire visée ou de l'ancrage local.",
            modulation="Le code NAF fixe le repère sectoriel de départ et la typologie ajuste la lecture (marché/marges pour une PME ; utilité sociale/territoire pour l'ESS). En cas de contradiction entre un discours optimiste et la réalité du secteur, l'auditeur garde la main sur le score brut et justifie son choix.",
            expanded=True,
        )
        c_a, c_b = st.columns(2)
        with c_a:
            dossier["typologie"] = st.selectbox(
                "Typologie de structure",
                options=["PME", "ESS"],
                index=0 if typo == "PME" else 1,
            )
            dossier["code_naf"] = st.text_input("Code NAF", value=str(dossier.get("code_naf", "62.02A")))
        with c_b:
            dossier["score_brut"] = st.slider(
                "Score brut initial (/100)",
                min_value=0.0,
                max_value=100.0,
                value=float(dossier.get("score_brut", 70.0)),
                step=1.0,
            )
        dossier["resume_marche_ia"] = st.text_area(
            "Analyse rédigée du marché, du territoire et de l'exposition IA (modifiable librement)",
            value=str(dossier.get("resume_marche_ia", "")),
            height=120,
        )

    with tab2:
        bloc_fiabilite_domaine(
            titre="2. Preuves datées & décote d'activité (%)",
            sources="Pièces justificatives datées de la cible (comptes, budgets, contrats signés, conventions, factures ou acomptes), réponses d'entretien (Q-01, Q-03, Q-05, Q-06), code NAF et typologie.",
            criteres="Valeur probante et date des pièces, part des engagements fermes face aux promesses, concentration clients/financeurs et tenue des marges.",
            modulation="Ce n'est pas une moyenne automatique : l'outil calcule une suggestion initiale à partir du profil, du NAF, des signaux du questionnaire et des preuves, puis l'auditeur module ou modère librement le curseur et rédige sa justification juste en dessous.",
            expanded=True,
        )
        st.caption(f"Construction de la suggestion : {suggestions['decomposition_decote']}")
        if analyse_q["signaux_detail"]:
            st.caption(
                f"Signaux entretien détectés : {analyse_q['nb_prudence']} indice(s) de prudence, "
                f"{analyse_q['nb_solidite']} indice(s) de solidité."
            )

        dossier["preuves_validees"] = st.checkbox(
            "Socle de preuves datées et cohérence avec l'entretien validés",
            value=bool(dossier.get("preuves_validees", True)),
        )
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            dossier["preuve_date"] = st.text_input("Date de la pièce probante", value=str(dossier.get("preuve_date", date.today())))
        with col_p2:
            dossier["preuve_description"] = st.text_input("Intitulé de la pièce probante", value=str(dossier.get("preuve_description", "")))

        sug_decote = suggestions["decote_ca_suggeree"]
        if st.button(f"Replacer le curseur sur la suggestion auto ({sug_decote:.0f} %)", key="reset_decote"):
            dossier["decote_ca_pct"] = sug_decote
            dossier["justif_decote_ca"] = texte_par_defaut_curseur("la décote d'activité", sug_decote, sug_decote, dossier)
            st.rerun()

        dossier["decote_ca_pct"] = st.slider(
            f"Décote prudente d'activité / CA (%) — suggestion auto : {sug_decote:.0f} %",
            min_value=0.0,
            max_value=50.0,
            value=float(dossier.get("decote_ca_pct", sug_decote)),
            step=1.0,
        )
        if not dossier.get("justif_decote_ca"):
            dossier["justif_decote_ca"] = texte_par_defaut_curseur(
                "la décote d'activité", float(dossier["decote_ca_pct"]), sug_decote, dossier
            )
        dossier["justif_decote_ca"] = st.text_area(
            "Explication / justification de la décote d'activité (%) (modifiable à votre guise)",
            value=str(dossier.get("justif_decote_ca", "")),
            height=90,
        )

    with tab3:
        bloc_fiabilite_domaine(
            titre="3. Exposition IA (%) & soutenabilité / falaise budgétaire ESS",
            sources="Repères d'exposition sectorielle associés au code NAF, réponses d'entretien (Q-04, Q-07, Q-09) et documents financiers/conventionnels (échéances de subventions/conventions, part des ressources propres, besoins d'adaptation).",
            criteres="Sensibilité de l'offre ou des processus à l'IA, coûts d'adaptation ou de montée en compétences, et — pour l'ESS — existence d'une falaise budgétaire non couverte à court terme.",
            modulation="L'outil place une suggestion initiale selon le code NAF et l'entretien ; face à une contradiction entre le discours du dirigeant et la réalité sectorielle ou financière, la prudence guide le repère initial mais l'auditeur ajuste librement le curseur, coche ou non l'alerte ESS et explique son choix sous le curseur.",
            expanded=True,
        )
        st.caption(f"Construction de la suggestion IA : {suggestions['decomposition_ia']}")

        sug_ia = suggestions["stress_ia_suggere"]
        if st.button(f"Replacer le curseur IA sur la suggestion auto ({sug_ia:.0f} %)", key="reset_ia"):
            dossier["stress_ia_pct"] = sug_ia
            dossier["justif_stress_ia"] = texte_par_defaut_curseur("l'exposition IA", sug_ia, sug_ia, dossier)
            st.rerun()

        dossier["stress_ia_pct"] = st.slider(
            f"Niveau de stress / exposition IA (%) — suggestion auto : {sug_ia:.0f} %",
            min_value=0.0,
            max_value=50.0,
            value=float(dossier.get("stress_ia_pct", sug_ia)),
            step=1.0,
        )
        if not dossier.get("justif_stress_ia"):
            dossier["justif_stress_ia"] = texte_par_defaut_curseur(
                "l'exposition IA", float(dossier["stress_ia_pct"]), sug_ia, dossier
            )
        dossier["justif_stress_ia"] = st.text_area(
            "Explication / justification de l'exposition IA (%) (modifiable à votre guise)",
            value=str(dossier.get("justif_stress_ia", "")),
            height=90,
        )
        if dossier["typologie"] == "ESS":
            dossier["falaise_budgetaire_active"] = st.checkbox(
                "Falaise budgétaire / dépendance à un financement non sécurisé à court terme",
                value=bool(dossier.get("falaise_budgetaire_active", False)),
            )

    with tab4:
        bloc_fiabilite_domaine(
            titre="4. Alertes bloquantes, points mineurs & arbitrage",
            sources="Écarts relevés entre le déclaratif de l'entretien (et ses signaux Q-01 à Q-10), le repère sectoriel/marché et les pièces datées, ainsi que les points de vigilance juridiques, financiers ou opérationnels constatés en audit.",
            criteres="Gravité et caractère bloquant d'un écart (rupture potentielle, preuve manquante, contradiction non levée, dépendance non sécurisée) versus point mineur ou amélioration progressive.",
            modulation="Plutôt que d'être noyées dans une moyenne, les alertes bloquantes pénalisent directement le score ajusté et bloquent un statut « Positif » plein tant qu'elles ne sont pas levées ; l'auditeur classe chaque écart selon sa portée réelle.",
            expanded=True,
        )
        if analyse_q["signaux_detail"]:
            st.markdown("**Détail transparent des signaux relevés dans l'entretien :**")
            st.dataframe(pd.DataFrame(analyse_q["signaux_detail"]), use_container_width=True)

        dossier["nb_alertes_bloquantes"] = st.number_input(
            "Nombre d'alertes bloquantes",
            min_value=0,
            max_value=10,
            value=int(dossier.get("nb_alertes_bloquantes", 0)),
            step=1,
        )
        dossier["nb_points_mineurs"] = st.number_input(
            "Nombre de points d'attention mineurs",
            min_value=0,
            max_value=10,
            value=int(dossier.get("nb_points_mineurs", 0)),
            step=1,
        )
        dossier["condition_suite"] = st.text_area(
            "Conditions ou prochaines étapes à suivre (modifiable librement)",
            value=str(dossier.get("condition_suite", "")),
            height=95,
        )

    with tab5:
        bilan = evaluer_dossier_complet(dossier)
        bloc_fiabilite_domaine(
            titre="5. Synthèse face au seuil de 65/100, risques, recommandations et note",
            sources="Consolidation du score ajusté, des 4 conditions cumulatives, des curseurs et justifications saisies par l'auditeur, des signaux d'entretien, des alertes et des commentaires de suivi.",
            criteres="Atteinte du seuil de 65/100 et validation cumulative des conditions propres au dossier (`Positif`, `Positif sous condition`, `Vigilance / Non positif`, `Défavorable`), hiérarchie des risques et clarté des conséquences en cas de non-suivi.",
            modulation="La décision et les recommandations découlent des règles explicites et des réglages de l'auditeur, qui conserve la liberté de modifier le texte de la note de synthèse avant export en Markdown ou Excel.",
            expanded=False,
        )

        st.subheader("Position face au score jugé positif (65 / 100)")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Score ajusté / 100", f"{bilan['score_ajuste']:.1f} / 100", f"{bilan['ecart_seuil']:+.1f} vs 65")
        with c2:
            st.metric("Statut du dossier", bilan["statut"])
        with c3:
            st.metric("Alertes bloquantes", str(dossier["nb_alertes_bloquantes"]))

        banniere = (
            f"**{dossier['nom_cible']} ({dossier['typologie']}) — Statut : {bilan['statut']}** "
            f"({bilan['score_ajuste']:.1f}/100, écart de {bilan['ecart_seuil']:+.1f} pt au seuil de {SEUIL_POSITIF:.0f}/100)."
        )
        if bilan["niveau"] == "success":
            st.success(banniere)
        elif bilan["niveau"] == "warning":
            st.warning(banniere)
        else:
            st.error(banniere)

        st.markdown("**Conditions cumulatives pour le statut « Positif » :**")
        for cond in bilan["conditions_liste"]:
            icone = "✅" if cond["validee"] else "❌"
            st.markdown(f"- {icone} **{cond['libelle']}** — {cond['detail']}")

        st.divider()
        col_r, col_p = st.columns(2)
        with col_r:
            st.subheader("Zones de risques")
            for r in bilan["zones_risques"]:
                st.markdown(f"- **{r['zone']}** (*Gravité : {r['gravite']}*) — {r['constat']}")

        with col_p:
            st.subheader("Recommandations et conséquences si non suivies")
            for rec in bilan["recommandations"]:
                st.markdown(
                    f"- **[{rec['type']}]** {rec['action']}\n"
                    f"  - *À court terme :* {rec['court_terme']}\n"
                    f"  - *En comité :* {rec['comite']}"
                )

        st.divider()
        st.subheader("Note de synthèse (compte-rendu rédigé)")
        note_editee = st.text_area(
            "Compte-rendu narratif (modifiable librement avant export)",
            value=bilan["note_synthese"],
            height=270,
        )
        bilan_export = dict(bilan)
        bilan_export["note_synthese"] = note_editee

        col_b1, col_b2, col_b3 = st.columns(3)
        with col_b1:
            st.download_button(
                label="Télécharger la note (.md)",
                data=note_editee.encode("utf-8"),
                file_name=f"note_synthese_{dossier['nom_cible'].lower().replace(' ', '_')}.md",
                mime="text/markdown",
            )
        with col_b2:
            st.download_button(
                label="Exporter Excel (.xlsx)",
                data=build_excel_export(dossier, bilan_export),
                file_name=f"audit_{dossier['nom_cible'].lower().replace(' ', '_')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        with col_b3:
            if st.button("Sauvegarder dans Supabase"):
                sb = init_supabase_client()
                if save_dossier_to_supabase(sb, dossier, bilan_export):
                    st.success("Dossier enregistré dans Supabase.")
                else:
                    st.warning("Supabase non connecté ou table indisponible : conservé en session.")


def main() -> None:
    st.set_page_config(page_title="Market & AI Audit", page_icon="📊", layout="wide")
    ensure_session_state()
    vue = render_sidebar()
    dossier = get_active_dossier()

    if vue == "Audit Marché & IA (Dossier actif)":
        render_vue_audit(dossier)
    elif vue == "Questionnaire Dirigeant (Dossier actif)":
        render_vue_questionnaire(dossier)
    else:
        render_vue_dossiers()


if __name__ == "__main__":
    main()
