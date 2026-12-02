import html
import io
import math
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

try:
    import plotly.graph_objects as go
except ImportError:  # pragma: no cover
    go = None  # type: ignore


NOM_SOLUTION = "Archétype Audit"
SIGNATURE_SOLUTION = "Confronter le déclaratif au réel. Éclairer l'avis expert."
MENTION_IDENTITE = (
    "Archétype Audit — Poste d'instruction, de pondération probatoire et d'avis expert "
    "(PME & ESS) • En amont du comité."
)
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

PIECES_PROBANTES_ATTENDUES: List[Dict[str, str]] = [
    {
        "id": "contrats_fermes",
        "label": "Contrats signés, bons de commande fermes ou carnet engagé",
        "attentes": "Vérifie la part de chiffre d'affaires déjà sécurisée par rapport aux intentions commerciales.",
    },
    {
        "id": "etats_financiers",
        "label": "Comptes annuels / bilans récents ou situation comptable intermédiaire",
        "attentes": "Contrôle la structure financière, les marges, la trésorerie et la solidité du modèle.",
    },
    {
        "id": "acomptes_encaissements",
        "label": "Factures émises, acomptes clients ou justificatifs de régularité des règlements",
        "attentes": "Valide la matérialité économique et l'engagement financier réel des clients ou financeurs.",
    },
    {
        "id": "conventions_agrements",
        "label": "Conventions pluriannuelles, arrêtés de subvention ou agréments / habilitations",
        "attentes": "Vérifie les échéances de financement (falaise budgétaire) et les barrières réglementaires/territoriales.",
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


def render_bandeau_bleu(
    dossier: Dict[str, Any],
    bilan: Optional[Dict[str, Any]] = None,
) -> None:
    """Affiche un bandeau d'en-tête bleu soigné et attractif aux couleurs d'Archétype Audit."""
    nom = html.escape(str(dossier.get("nom_cible", "Dossier")))
    typo = html.escape(str(dossier.get("typologie", "PME")))
    naf = html.escape(str(dossier.get("code_naf", "")))
    cp = html.escape(str(dossier.get("code_postal", "")))
    montant = float(dossier.get("montant_ke", 0.0))

    badge_droite = ""
    if bilan is not None:
        score = float(bilan["score_ajuste"])
        ecart = float(bilan["ecart_seuil"])
        statut = html.escape(str(bilan["statut"]))
        badge_droite = (
            f'<div style="background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.35); '
            f'border-radius: 10px; padding: 10px 16px; text-align: right; min-width: 175px;">'
            f'<div style="font-size: 22px; font-weight: 800; color: #ffffff; line-height: 1.1;">{score:.1f} / 100</div>'
            f'<div style="font-size: 11.5px; color: #dbeafe; margin-top: 2px;">Écart seuil : <strong>{ecart:+.1f} pt</strong></div>'
            f'<div style="font-size: 11.5px; font-weight: 700; color: #ffffff; margin-top: 4px;">Avis expert : {statut}</div>'
            f'</div>'
        )

    bandeau_html = (
        f'<div style="background: linear-gradient(120deg, #0f294a 0%, #1d4ed8 58%, #2563eb 100%); '
        f'color: #ffffff; padding: 18px 22px; border-radius: 12px; margin-bottom: 16px; '
        f'box-shadow: 0 6px 18px rgba(15, 41, 74, 0.16); display: flex; justify-content: space-between; '
        f'align-items: center; gap: 16px; flex-wrap: wrap;">'
        f'<div style="flex: 1; min-width: 260px;">'
        f'<div style="font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; '
        f'color: #bfdbfe;">{html.escape(NOM_SOLUTION)} • AVIS EXPERT (EN AMONT DU COMITÉ)</div>'
        f'<div style="font-size: 22px; font-weight: 800; margin: 4px 0 4px 0; color: #ffffff;">'
        f'{nom} <span style="font-size: 14px; font-weight: 500; color: #dbeafe;">({typo})</span></div>'
        f'<div style="font-size: 12px; font-style: italic; color: #eff6ff; margin-bottom: 6px;">'
        f'{html.escape(SIGNATURE_SOLUTION)}</div>'
        f'<div style="font-size: 12px; color: #dbeafe;">'
        f'Code NAF : <strong style="color:#ffffff;">{naf}</strong> • '
        f'Code postal : <strong style="color:#ffffff;">{cp}</strong> • '
        f'Opération : <strong style="color:#ffffff;">{montant:.0f} k€</strong> • '
        f'Seuil positif : <strong style="color:#ffffff;">{SEUIL_POSITIF:.0f}/100</strong></div>'
        f'</div>'
        f'{badge_droite}'
        f'</div>'
    )
    st.markdown(bandeau_html, unsafe_allow_html=True)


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


def observations_bases_souveraines(dossier: Dict[str, Any]) -> Dict[str, str]:
    """Produit des observations structurées issues des bases souveraines (INSEE, DARES, DREES, Céreq, France Compétences)."""
    naf = str(dossier.get("code_naf", "71.12B")).upper().strip()
    cp = str(dossier.get("code_postal", "35000")).strip()
    typo = str(dossier.get("typologie", "PME")).upper().strip()
    prefix = "".join(ch for ch in naf if ch.isdigit())[:2]

    if prefix in {"58", "62", "63", "70", "71", "72", "73", "85"}:
        demande_obs = (
            f"INSEE / France Compétences (NAF {naf}, zone {cp}) : demande soutenue sur les prestations techniques, "
            f"numériques ou de conseil, mais forte exigence de spécialisation et de preuve de valeur ajoutée."
        )
        concurrence_obs = (
            f"INSEE / DARES : tissu dense de prestataires et d'acteurs indépendants sur le segment {naf} ; "
            f"pression tarifaire sur les offres standards et tensions de recrutement sur les profils qualifiés."
        )
        barrieres_obs = (
            "France Compétences / cadres sectoriels : barrières d'entrée modérées à l'entrée brute, mais "
            "fortes exigences de certifications, références vérifiables, réputation et spécialisation métier."
        )
        trajectoire_obs = (
            f"DARES / Céreq ({typo}) : trajectoire cohérente si la cible combine différenciation sur-mesure "
            f"et montée en compétences des équipes face aux évolutions d'outils."
        )
    elif prefix in {"86", "87", "88", "90", "91", "93", "94"}:
        demande_obs = (
            f"DREES / INSEE (NAF {naf}, zone {cp}) : besoins structurels marqués sur le territoire, "
            f"mais fortement dépendants des budgets publics, des conventions et de la solvabilité locale."
        )
        concurrence_obs = (
            f"DREES / DARES : concurrence mixte (associations, coopératives, opérateurs privés) avec "
            f"contraintes fortes sur les coûts salariaux et les tensions de recrutement sur la zone {cp}."
        )
        barrieres_obs = (
            "Cadres réglementaires / agréments : barrières d'entrée élevées (agréments, conventionnements, "
            "habilitations, normes d'accueil ou d'accompagnement) protégeant les acteurs établis."
        )
        trajectoire_obs = (
            f"DREES / Céreq ({typo}) : ancrage territorial déterminant ; la trajectoire exige de sécuriser "
            f"les échéances de financement et l'équilibre du modèle économique."
        )
    else:
        demande_obs = (
            f"INSEE (NAF {naf}, zone {cp}) : activité soumise aux cycles d'investissement et de consommation "
            f"de la zone {cp}, avec un potentiel dépendant du positionnement local."
        )
        concurrence_obs = (
            f"INSEE / DARES : concurrence locale et nationale selon les segments, avec sensibilité aux coûts "
            f"d'approvisionnement, d'énergie/logistique et aux délais de décision client."
        )
        barrieres_obs = (
            "Normes & savoir-faire : barrières d'entrée liées à l'équipement, aux normes techniques, aux "
            "délais d'exécution et à la fiabilité opérationnelle."
        )
        trajectoire_obs = (
            f"DARES / Céreq ({typo}) : cohérence conditionnée à la maîtrise des marges, des capacités "
            f"humaines et de l'adéquation au marché local."
        )

    return {
        "demande": demande_obs,
        "concurrence": concurrence_obs,
        "barrieres": barrieres_obs,
        "trajectoire": trajectoire_obs,
    }


def normaliser_pieces_dossier(dossier: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Garantit la structure des pièces probantes cochées et datées sur le dossier."""
    existantes = dossier.get("pieces_probantes")
    if not isinstance(existantes, dict):
        existantes = {}
    resultat: Dict[str, Dict[str, Any]] = {}
    for p in PIECES_PROBANTES_ATTENDUES:
        pid = p["id"]
        item = existantes.get(pid) or {}
        resultat[pid] = {
            "cochee": bool(item.get("cochee", False)),
            "date_piece": str(item.get("date_piece") or ""),
            "commentaire": str(item.get("commentaire") or ""),
        }
    return resultat


def default_dossiers() -> List[Dict[str, Any]]:
    """Fournit un dossier exemple SAS Atelier Bretagne et un dossier exemple ESS."""
    today_str = str(date.today())
    return [
        {
            "id": "demo-atelier-bretagne",
            "nom_cible": "SAS Atelier Bretagne",
            "typologie": "PME",
            "code_postal": "35000",
            "code_naf": "71.12B",
            "montant_ke": 850.0,
            "score_brut": 72.0,
            "note_demande": 76.0,
            "note_concurrence": 66.0,
            "note_barrieres": 72.0,
            "note_trajectoire": 70.0,
            "decote_ca_pct": 12.0,
            "justif_decote_ca": (
                "Décote prudente de 12 % retenue : le carnet signé couvre 60 % de l'objectif annuel "
                "et des acomptes sont versés, mais deux contrats du second semestre restent en attente "
                "et les 3 premiers clients pèsent 42 %."
            ),
            "stress_ia_pct": 10.0,
            "justif_stress_ia": (
                "Exposition IA modérée à 10 % : l'IA accélère le chiffrage et la documentation technique, "
                "tandis que le cœur de métier sur-mesure et terrain reste peu automatisable."
            ),
            "analyse_ia_detail": (
                "L'IA est utilisée comme levier de productivité sur le devis et la préparation documentaire ; "
                "le risque d'automatisation directe de l'offre est limité à court terme, mais une veille "
                "sur les outils métiers et une montée en compétences restent utiles."
            ),
            "falaise_budgetaire_active": False,
            "falaise_horizon_mois": 0,
            "falaise_montant_ke": 0.0,
            "falaise_plan_relais": "Non applicable en tant que PME commerciale sans subvention d'exploitation structurante.",
            "justif_falaise_ess": "Aucune falaise budgétaire ESS identifiée sur ce dossier PME.",
            "nb_alertes_bloquantes": 0,
            "nb_points_mineurs": 2,
            "preuves_validees": True,
            "pieces_probantes": {
                "contrats_fermes": {
                    "cochee": True,
                    "date_piece": today_str,
                    "commentaire": "Carnet de commandes signé couvrant 60 % du prévisionnel annuel.",
                },
                "etats_financiers": {
                    "cochee": True,
                    "date_piece": "2026-04-15",
                    "commentaire": "Bilans N-1 et N-2 fournis, marges cohérentes en rythme normal.",
                },
                "acomptes_encaissements": {
                    "cochee": True,
                    "date_piece": today_str,
                    "commentaire": "Acomptes clients encaissés sur les principaux chantiers engagés.",
                },
                "conventions_agrements": {
                    "cochee": False,
                    "date_piece": "",
                    "commentaire": "Pas de convention publique ; deux signatures du S2 encore déclaratives.",
                },
            },
            "resume_marche_ia": (
                "Positionnement technique et sur-mesure en Bretagne avec un bon ancrage local, face à une "
                "concurrence vive sur le standard et à une concentration clients à surveiller."
            ),
            "resume_preuves_entretien": (
                "Les pièces comptables et commandes fermes sont datées et cohérentes avec l'entretien, "
                "mais l'absence de signature formelle sur les deux dossiers du S2 justifie de maintenir "
                "une décote prudente."
            ),
            "condition_suite": (
                "Suivre la signature des deux contrats du second semestre, l'embauche du technicien et "
                "la concentration sur les 3 premiers clients."
            ),
            "diagnostic_editable": "",
            "recommandations_editables": "",
            "avis_editable": "",
            "entretiens": {
                "Q-01": "Nous avons un carnet de commandes signé couvrant 60 % de l'objectif annuel avec des clients récurrents en Bretagne, mais la signature de deux gros contrats sur le second semestre reste en attente de validation budgétaire.",
                "Q-02": "Sur le standard à bas prix, la concurrence est forte, mais notre valeur ajoutée sur-mesure, nos délais courts et notre proximité terrain nous permettent de défendre nos offres auprès des donneurs d'ordre régionaux.",
                "Q-03": "Notre marge brute est saine lorsque l'atelier tourne à un niveau régulier, mais une baisse d'activité ou un retard de livraison crée une tension rapide sur nos charges fixes et notre trésorerie.",
                "Q-04": "L'IA nous aide déjà à chiffrer plus vite les devis et à préparer la documentation technique, mais l'essentiel de notre prestation reste un travail de terrain, d'adaptation sur-mesure et de fabrication artisanale peu automatisable.",
                "Q-05": "Nous disposons des bilans comptables des deux derniers exercices, d'un état des commandes fermes daté et d'acomptes encaissés sur les principaux chantiers, même si certaines prévisions commerciales restent encore déclaratives.",
                "Q-06": "Nos trois premiers clients représentent environ 42 % du chiffre d'affaires, ce qui constitue un point de vigilance si l'un d'eux reporte ou réduit ses commandes.",
                "Q-07": "Non applicable en tant que PME commerciale classique (pas de dépendance à des subventions ou conventions d'exploitation), même si certaines aides à l'investissement restent soumises à calendrier.",
                "Q-08": "L'atelier est implanté localement en Bretagne avec un fort ancrage territorial, des fournisseurs régionaux et un rôle reconnu dans le maintien d'emplois qualifiés sur le bassin local.",
                "Q-09": "L'équipe actuelle maîtrise bien les savoir-faire de production et de pose, mais le recrutement d'un technicien supplémentaire reste un point de vigilance pour absorber le pic d'activité sans retard.",
                "Q-10": "Nous suivons chaque mois le carnet de commandes, la marge par affaire et la trésorerie, avec un plan de repli consistant à différer certains achats non urgents en cas de décalage client.",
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
            "note_demande": 74.0,
            "note_concurrence": 66.0,
            "note_barrieres": 72.0,
            "note_trajectoire": 58.0,
            "decote_ca_pct": 10.0,
            "justif_decote_ca": "Décote de 10 % sur les recettes propres dans l'attente de la confirmation écrite du renouvellement de convention.",
            "stress_ia_pct": 6.0,
            "justif_stress_ia": "Exposition IA faible à 6 % sur une activité locale d'insertion, de réemploi et d'accompagnement.",
            "analyse_ia_detail": "Faible exposition à l'automatisation directe du cœur d'activité ; opportunité simple de gain de temps administratif.",
            "falaise_budgetaire_active": True,
            "falaise_horizon_mois": 9,
            "falaise_montant_ke": 75.0,
            "falaise_plan_relais": "Plan de relais en cours de structuration (recherche de co-financements et développement des prestations propres).",
            "justif_falaise_ess": "Falaise budgétaire signalée à 9 mois sur 75 k€ de financements conventionnés : point bloquant tant que le relais n'est pas sécurisé.",
            "nb_alertes_bloquantes": 1,
            "nb_points_mineurs": 1,
            "preuves_validees": True,
            "pieces_probantes": {
                "contrats_fermes": {
                    "cochee": True,
                    "date_piece": today_str,
                    "commentaire": "Prestations en cours sur le territoire.",
                },
                "etats_financiers": {
                    "cochee": True,
                    "date_piece": today_str,
                    "commentaire": "Budget prévisionnel et comptes fournis.",
                },
                "acomptes_encaissements": {
                    "cochee": False,
                    "date_piece": "",
                    "commentaire": "Reliquat de convention à confirmer.",
                },
                "conventions_agrements": {
                    "cochee": True,
                    "date_piece": today_str,
                    "commentaire": "Convention actuelle fournie, échéance à 9 mois.",
                },
            },
            "resume_marche_ia": "Fort ancrage territorial et utilité sociale reconnue, mais vulnérabilité financière liée à l'échéance d'une convention.",
            "resume_preuves_entretien": "Pièces datées fournies, mais renouvellement non encore acté par écrit.",
            "condition_suite": "Sécuriser par écrit le relais financier avant toute décision d'engagement.",
            "diagnostic_editable": "",
            "recommandations_editables": "",
            "avis_editable": "",
            "entretiens": {
                "Q-07": "Renouvellement de convention en attente, risque de falaise si retard.",
                "Q-08": "Fort ancrage local et utilité sociale reconnue sur le territoire.",
            },
        },
    ]


def analyser_questionnaire_par_question(dossier: Dict[str, Any]) -> List[Dict[str, str]]:
    """Produit une lecture claire question par question (Q-01 à Q-10) : déclaratif, repère/faits et signaux."""
    entretiens: Dict[str, str] = dossier.get("entretiens") or {}
    obs = observations_bases_souveraines(dossier)
    pieces = normaliser_pieces_dossier(dossier)
    nb_pieces_cochees = sum(1 for v in pieces.values() if v["cochee"])

    lignes: List[Dict[str, str]] = []
    for q in QUESTIONS_ENTRETIEN:
        code = q["code"]
        theme = q["theme"]
        rep = str(entretiens.get(code) or "").strip()

        if not rep:
            lignes.append({
                "question": f"{code} — {theme}",
                "declaratif": "Non renseigné à ce stade.",
                "confrontation": "À compléter lors de l'entretien et à croiser avec les pièces datées.",
                "signal": "Point incomplet à documenter.",
            })
            continue

        rep_low = rep.lower()
        prudences = [m for m in MOTS_PRUDENCE if m in rep_low]
        solidites = [m for m in MOTS_SOLIDITE if m in rep_low]

        if code in {"Q-01", "Q-02", "Q-08"}:
            repere_factuel = obs["demande"] if code == "Q-01" else (obs["concurrence"] if code == "Q-02" else obs["trajectoire"])
        elif code in {"Q-03", "Q-05", "Q-06"}:
            repere_factuel = f"{nb_pieces_cochees}/{len(PIECES_PROBANTES_ATTENDUES)} catégories de pièces probantes cochées sur le dossier."
        elif code == "Q-04":
            repere_factuel = f"Curseur IA réglé à {float(dossier.get('stress_ia_pct', 10.0)):.0f} % ; {obs['barrieres']}"
        elif code == "Q-07":
            if str(dossier.get("typologie", "PME")).upper() == "ESS":
                repere_factuel = (
                    f"Falaise budgétaire {'ACTIVE' if dossier.get('falaise_budgetaire_active') else 'non cochée'} "
                    f"(horizon {dossier.get('falaise_horizon_mois', 0)} mois)."
                )
            else:
                repere_factuel = "Profil PME : pas de falaise de subvention/convention d'exploitation."
        else:
            repere_factuel = f"Socle probant global {'validé' if dossier.get('preuves_validees') else 'à renforcer'}."

        if prudences and solidites:
            signal = f"Équilibre à vérifier : points d'appui ({', '.join(solidites[:3])}) mais vigilances ({', '.join(prudences[:3])})."
        elif prudences:
            signal = f"Vigilance / prudence : mentions de {', '.join(prudences[:4])} à vérifier par des preuves datées."
        elif solidites:
            signal = f"Point d'appui déclaré : mentions de {', '.join(solidites[:4])} à corroborer par les pièces."
        else:
            signal = "Réponse factuelle sans mot-clé d'alerte automatique."

        lignes.append({
            "question": f"{code} — {theme}",
            "declaratif": rep,
            "confrontation": repere_factuel,
            "signal": signal,
        })

    return lignes


def suggerer_pourcentages_initiaux(dossier: Dict[str, Any]) -> Dict[str, Any]:
    """Calcule une suggestion initiale de décote CA (%) et d'exposition IA (%) et détaille la construction."""
    typo = str(dossier.get("typologie", "PME")).upper().strip()
    naf = str(dossier.get("code_naf", "")).upper().strip()
    entretiens: Dict[str, str] = dossier.get("entretiens") or {}
    lignes_q = analyser_questionnaire_par_question(dossier)

    texte_q = " ".join(str(v) for v in entretiens.values()).lower()
    texte_q04 = str(entretiens.get("Q-04") or "").lower()

    nb_prudence = sum(1 for m in MOTS_PRUDENCE if m in texte_q)
    nb_solidite = sum(1 for m in MOTS_SOLIDITE if m in texte_q)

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

    delta_q_decote = 0.0
    if nb_prudence > 0:
        delta_q_decote += min(8.0, float(nb_prudence) * 2.0)
    if nb_solidite > 0:
        delta_q_decote -= min(4.0, float(nb_solidite) * 1.0)

    delta_q_ia = 0.0
    if any(m in texte_q04 or m in texte_q for m in ["automatis", "ia", "intelligence artificielle", "obsolesc", "copier"]):
        delta_q_ia += 4.0
    if any(m in texte_q04 or m in texte_q for m in ["terrain", "humain", "présentiel", "sur-mesure"]):
        delta_q_ia -= 2.0

    pieces = normaliser_pieces_dossier(dossier)
    nb_cochees = sum(1 for v in pieces.values() if v["cochee"])
    delta_preuves_decote = 0.0
    if not bool(dossier.get("preuves_validees", True)) or nb_cochees < 2:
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
        "nb_prudence": nb_prudence,
        "nb_solidite": nb_solidite,
        "lignes_q": lignes_q,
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


def calculer_detail_score_ajuste(dossier: Dict[str, Any]) -> Dict[str, Any]:
    """Calcule la note pondérée / ajustée sur 100 (non une moyenne simple des 5 domaines)."""
    score_brut = float(dossier.get("score_brut", 70.0))
    decote_ca = float(dossier.get("decote_ca_pct", 0.0))
    stress_ia = float(dossier.get("stress_ia_pct", 0.0))
    nb_bloquantes = int(dossier.get("nb_alertes_bloquantes", 0))
    nb_mineurs = int(dossier.get("nb_points_mineurs", 0))
    preuves_validees = bool(dossier.get("preuves_validees", True))
    typo = str(dossier.get("typologie", "PME")).upper().strip()
    falaise_ess = bool(dossier.get("falaise_budgetaire_active", False))

    retenue_decote = round(max(0.0, (decote_ca - 10.0) * 0.35), 1) if decote_ca > 10.0 else 0.0
    retenue_ia = round(max(0.0, (stress_ia - 10.0) * 0.35), 1) if stress_ia > 10.0 else 0.0
    retenue_preuves = 0.0 if preuves_validees else 8.0
    retenue_falaise = 10.0 if (typo == "ESS" and falaise_ess) else 0.0
    retenue_alertes = round(nb_bloquantes * 10.0 + nb_mineurs * 2.0, 1)

    total_retenues = round(
        retenue_decote + retenue_ia + retenue_preuves + retenue_falaise + retenue_alertes,
        1,
    )
    score_ajuste = round(max(0.0, min(100.0, score_brut - total_retenues)), 1)

    explication = (
        f"Note pondérée (et non une moyenne simple des 5 domaines) : score brut {score_brut:.1f}/100 "
        f"- retenues {total_retenues:.1f} pt (décote >10% : -{retenue_decote:.1f}, IA >10% : -{retenue_ia:.1f}, "
        f"preuves : -{retenue_preuves:.1f}, falaise ESS : -{retenue_falaise:.1f}, "
        f"alertes/mineurs : -{retenue_alertes:.1f}) = {score_ajuste:.1f}/100."
    )

    return {
        "score_ajuste": score_ajuste,
        "score_brut": score_brut,
        "total_retenues": total_retenues,
        "explication": explication,
    }


def construire_diagnostic_7_leviers(dossier: Dict[str, Any], score_ajuste: float) -> List[Dict[str, str]]:
    """Formule un diagnostic concret et lisible sur les 7 leviers marché, clients, prix et offre."""
    typo = str(dossier.get("typologie", "PME")).upper().strip()
    naf = str(dossier.get("code_naf", "71.12B")).upper().strip()
    decote_ca = float(dossier.get("decote_ca_pct", 10.0))
    stress_ia = float(dossier.get("stress_ia_pct", 10.0))
    falaise = bool(dossier.get("falaise_budgetaire_active", False))
    pieces = normaliser_pieces_dossier(dossier)
    nb_pieces = sum(1 for v in pieces.values() if v["cochee"])

    note_demande = float(dossier.get("note_demande", 72.0))
    note_concurrence = float(dossier.get("note_concurrence", 70.0))
    note_barrieres = float(dossier.get("note_barrieres", 70.0))
    note_trajectoire = float(dossier.get("note_trajectoire", 70.0))

    secteur_verdict = (
        f"Secteur porteur / dynamique sur le repère {naf} (note demande {note_demande:.0f}/100)"
        if note_demande >= 65.0
        else f"Secteur à demande modérée ou sous tension sur le repère {naf} (note demande {note_demande:.0f}/100)"
    )

    if typo == "ESS" and falaise:
        ca_verdict = (
            f"CA / financements partiellement exposés : falaise budgétaire signalée"
            + (f" à {dossier.get('falaise_horizon_mois', 0)} mois" if dossier.get("falaise_horizon_mois") else "")
            + f" et décote prudente de {decote_ca:.0f} %."
        )
    elif decote_ca <= 12.0 and nb_pieces >= 2:
        ca_verdict = f"CA relativement assuré sur le socle vérifié ({nb_pieces}/4 pièces cochées, décote prudente de {decote_ca:.0f} %)."
    else:
        ca_verdict = f"CA à sécuriser : décote prudente de {decote_ca:.0f} % à croiser avec les engagements fermes et pièces datées."

    perspectives_verdict = (
        f"Perspectives positives mais encadrées (note trajectoire {note_trajectoire:.0f}/100, note pondérée {score_ajuste:.1f}/100)"
        if note_trajectoire >= 65.0 and score_ajuste >= 65.0
        else f"Perspectives à consolider (note trajectoire {note_trajectoire:.0f}/100, note pondérée {score_ajuste:.1f}/100 face au seuil de 65/100)."
    )

    concurrence_verdict = (
        f"Concurrence maîtrisée / positionnement défendable (note concurrence {note_concurrence:.0f}/100)"
        if note_concurrence >= 65.0
        else f"Concurrence forte ou pression concurrentielle marquée (note concurrence {note_concurrence:.0f}/100)."
    )

    entretiens = dossier.get("entretiens") or {}
    q06_txt = str(entretiens.get("Q-06") or "").lower()
    if any(k in q06_txt for k in ["42 %", "concentration", "dépendance", "trois premiers", "cinq premiers"]):
        clients_verdict = "Clients présents mais concentration à surveiller (risque si un client ou financeur clé reporte ou se retire)."
    else:
        clients_verdict = "Base clients / partenaires identifiée à vérifier par l'ancienneté et la récurrence des commandes."

    if stress_ia >= 20.0 or decote_ca >= 20.0:
        prix_verdict = "Prix et marges sous vigilance : sensibilité aux tarifs, aux coûts d'adaptation ou aux remises face à la concurrence."
    else:
        prix_verdict = "Prix cohérents avec le positionnement retenu, sous réserve de maintenir les marges sur chaque affaire."

    if note_barrieres >= 68.0 and stress_ia < 20.0:
        offre_verdict = f"Offre suffisamment différenciante (note barrières/positionnement {note_barrieres:.0f}/100, stress IA {stress_ia:.0f} %)."
    else:
        offre_verdict = f"Différenciation de l'offre à renforcer face aux alternatives ou à l'IA (note {note_barrieres:.0f}/100, stress IA {stress_ia:.0f} %)."

    return [
        {"levier": "Secteur", "diagnostic": secteur_verdict},
        {"levier": "CA / Ressources", "diagnostic": ca_verdict},
        {"levier": "Perspectives", "diagnostic": perspectives_verdict},
        {"levier": "Concurrence", "diagnostic": concurrence_verdict},
        {"levier": "Clients", "diagnostic": clients_verdict},
        {"levier": "Prix & marges", "diagnostic": prix_verdict},
        {"levier": "Offre", "diagnostic": offre_verdict},
    ]


def texte_diagnostic_par_defaut(dossier: Dict[str, Any], score_ajuste: float) -> str:
    """Génère le texte de base du diagnostic opérationnel, entièrement modifiable ou réécrivable."""
    leviers = construire_diagnostic_7_leviers(dossier, score_ajuste)
    return "\n".join(f"- {item['levier']} : {item['diagnostic']}" for item in leviers)


def construire_recommandations_structurees(dossier: Dict[str, Any], score_ajuste: float) -> List[Dict[str, str]]:
    """Construit les recommandations et leurs conséquences à court terme et pour l'avis expert."""
    typologie = str(dossier.get("typologie", "PME")).upper().strip()
    nb_bloquantes = int(dossier.get("nb_alertes_bloquantes", 0))
    nb_mineurs = int(dossier.get("nb_points_mineurs", 0))
    preuves_validees = bool(dossier.get("preuves_validees", True))
    stress_ia_pct = float(dossier.get("stress_ia_pct", 0.0))
    decote_ca_pct = float(dossier.get("decote_ca_pct", 0.0))
    falaise_ess = bool(dossier.get("falaise_budgetaire_active", False))

    condition_typologie_ok = (not falaise_ess) if typologie == "ESS" else (decote_ca_pct <= 20.0)
    risque_ia_eleve = stress_ia_pct >= 20.0
    score_ok = score_ajuste >= SEUIL_POSITIF

    recommandations: List[Dict[str, str]] = []

    if not score_ok:
        recommandations.append({
            "type": "Consolidation globale",
            "action": f"Renforcer les fondamentaux du dossier pour atteindre au moins {SEUIL_POSITIF:.0f}/100.",
            "court_terme": "Persistance de fragilités opérationnelles ou financières sur l'activité courante.",
            "avis_expert": "L'avis expert reste réservé ou non positif tant que le seuil de 65/100 n'est pas conforté.",
        })

    if not condition_typologie_ok:
        if typologie == "ESS":
            recommandations.append({
                "type": "Condition préalable ESS",
                "action": "Sécuriser les renouvellements de financements ou formaliser un plan de relais chiffré.",
                "court_terme": "Risque de tension de trésorerie ou de contraction d'activité à l'échéance des financements.",
                "avis_expert": "L'avis expert conditionne la validation à la sécurisation du relais financier ou à une révision du périmètre.",
            })
        else:
            recommandations.append({
                "type": "Condition préalable PME",
                "action": "Vérifier les engagements clients, la tenue des marges et les leviers face à la concurrence.",
                "court_terme": "Risque d'écart entre chiffre d'affaires prévu et réalisé avec tension sur la trésorerie.",
                "avis_expert": "L'avis expert recommande d'exiger des preuves commerciales complémentaires ou d'ajuster le dimensionnement.",
            })

    if risque_ia_eleve:
        recommandations.append({
            "type": "Plan d'adaptation IA",
            "action": "Préciser la stratégie de défense de valeur, les gains attendus et le budget d'adaptation IA.",
            "court_terme": "Risque de compression des marges ou de perte d'attractivité face à des solutions automatisées.",
            "avis_expert": "L'avis expert assortit sa recommandation d'une réserve ciblée sur l'adaptation IA.",
        })

    if not preuves_validees:
        recommandations.append({
            "type": "Vérification probatoire",
            "action": "Fournir des pièces datées probantes et lever les écarts constatés lors de l'entretien.",
            "court_terme": "Absence de validation objective des hypothèses financières, commerciales ou d'impact.",
            "avis_expert": "L'avis expert invite à différer l'instruction définitive tant que le socle probant n'est pas complet.",
        })

    if nb_mineurs > 0:
        recommandations.append({
            "type": "Encadrement & suivi",
            "action": f"Mettre en place un suivi ciblé sur les {nb_mineurs} point(s) mineur(s) identifié(s).",
            "court_terme": "Risque de dérive progressive sur un point secondaire en l'absence de suivi.",
            "avis_expert": "L'avis expert oriente vers un statut positif sous condition avec points de vigilance suivis.",
        })

    if not recommandations:
        recommandations.append({
            "type": "Suivi courant",
            "action": "Maintenir le suivi régulier des indicateurs clés et vérifier la tenue des engagements.",
            "court_terme": "Pas d'alerte immédiate dès lors que l'exécution reste conforme au plan.",
            "avis_expert": "L'avis expert conclut à un dossier solide sous réserve du respect des engagements.",
        })

    return recommandations


def texte_recommandations_par_defaut(dossier: Dict[str, Any], score_ajuste: float) -> str:
    """Génère le texte de base des recommandations et conséquences, entièrement modifiable ou réécrivable."""
    recos = construire_recommandations_structurees(dossier, score_ajuste)
    return "\n".join(
        f"- [{rec['type']}] {rec['action']} | À court terme si non suivi : {rec['court_terme']} | Pour l'avis expert si non suivi : {rec['avis_expert']}"
        for rec in recos
    )


def construire_donnees_radar(dossier: Dict[str, Any], score_ajuste: float) -> Dict[str, Any]:
    """Prépare les 3 courbes de la toile d'araignée : A priori (déclaratif), Seuil 65 % et Note pondérée."""
    pieces = normaliser_pieces_dossier(dossier)
    nb_cochees = sum(1 for v in pieces.values() if v["cochee"])

    base_declaratif = round(
        (
            float(dossier.get("note_demande", 72.0))
            + float(dossier.get("note_concurrence", 70.0))
            + float(dossier.get("note_barrieres", 70.0))
            + float(dossier.get("note_trajectoire", 70.0))
        ) / 4.0,
        1,
    )
    a_priori_ca = round(min(100.0, max(0.0, 100.0 - max(0.0, float(dossier.get("decote_ca_pct", 10.0)) * 0.5))), 1)
    a_priori_ia = round(min(100.0, max(0.0, 100.0 - max(0.0, float(dossier.get("stress_ia_pct", 10.0)) * 0.5))), 1)
    a_priori_preuves = 85.0 if nb_cochees >= 2 else 65.0
    a_priori_red_flags = 90.0 if int(dossier.get("nb_alertes_bloquantes", 0)) == 0 else 60.0
    a_priori_global = round(min(100.0, max(float(dossier.get("score_brut", 72.0)), base_declaratif)), 1)

    score_preuves = round((nb_cochees / len(PIECES_PROBANTES_ATTENDUES)) * 100.0, 1)
    if not bool(dossier.get("preuves_validees", True)):
        score_preuves = max(0.0, score_preuves - 25.0)
    else:
        score_preuves = min(100.0, max(score_preuves, 65.0))

    resilience_ia = round(max(0.0, min(100.0, 100.0 - float(dossier.get("stress_ia_pct", 10.0)) * 2.0)), 1)
    soutenabilite_financiere = round(
        max(
            0.0,
            min(
                100.0,
                100.0
                - float(dossier.get("decote_ca_pct", 10.0)) * 2.0
                - (25.0 if (str(dossier.get("typologie", "PME")).upper() == "ESS" and dossier.get("falaise_budgetaire_active")) else 0.0),
            ),
        ),
        1,
    )
    maitrise_red_flags = round(
        max(
            0.0,
            min(
                100.0,
                100.0
                - int(dossier.get("nb_alertes_bloquantes", 0)) * 35.0
                - int(dossier.get("nb_points_mineurs", 0)) * 10.0,
            ),
        ),
        1,
    )

    axes = [
        "Marché & Offre",
        "Preuves datées",
        "Résilience IA",
        "Finance & Soutenabilité",
        "Absence Red Flags",
        "Note globale",
    ]
    valeurs_a_priori = [
        base_declaratif,
        a_priori_preuves,
        a_priori_ia,
        a_priori_ca,
        a_priori_red_flags,
        a_priori_global,
    ]
    valeurs_ponderees = [
        base_declaratif,
        score_preuves,
        resilience_ia,
        soutenabilite_financiere,
        maitrise_red_flags,
        score_ajuste,
    ]
    seuil_reference = [SEUIL_POSITIF] * len(axes)

    return {
        "axes": axes,
        "valeurs_a_priori": valeurs_a_priori,
        "valeurs_ponderees": valeurs_ponderees,
        "seuil_reference": seuil_reference,
    }


def evaluer_dossier_complet(dossier: Dict[str, Any]) -> Dict[str, Any]:
    """Évalue le seuil à 65/100, la conditionnalité, les risques, recos, conséquences et avis expert rédigé."""
    typologie = str(dossier.get("typologie", "PME")).upper().strip()
    nom_cible = str(dossier.get("nom_cible", "Dossier sans nom")).strip()
    detail_score = calculer_detail_score_ajuste(dossier)
    score_ajuste = detail_score["score_ajuste"]
    ecart_seuil = round(score_ajuste - SEUIL_POSITIF, 1)

    nb_bloquantes = int(dossier.get("nb_alertes_bloquantes", 0))
    nb_mineurs = int(dossier.get("nb_points_mineurs", 0))
    preuves_validees = bool(dossier.get("preuves_validees", True))
    stress_ia_pct = float(dossier.get("stress_ia_pct", 0.0))
    decote_ca_pct = float(dossier.get("decote_ca_pct", 0.0))
    falaise_ess = bool(dossier.get("falaise_budgetaire_active", False))

    justif_decote = str(dossier.get("justif_decote_ca", "")).strip()
    justif_ia = str(dossier.get("justif_stress_ia", "")).strip()
    justif_falaise = str(dossier.get("justif_falaise_ess", "")).strip()
    pieces = normaliser_pieces_dossier(dossier)
    nb_pieces_cochees = sum(1 for v in pieces.values() if v["cochee"])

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
            "libelle": f"Note pondérée supérieure ou égale à {SEUIL_POSITIF:.0f}/100",
            "validee": score_ok,
            "detail": f"{score_ajuste:.1f}/100 ({ecart_seuil:+.1f} pt vs seuil)",
        },
        {
            "libelle": "Absence de Red Flag / alerte bloquante",
            "validee": sans_blocage,
            "detail": "Aucun Red Flag bloquant" if sans_blocage else f"{nb_bloquantes} Red Flag(s) bloquant(s)",
        },
        {
            "libelle": "Preuves datées et cohérence d'entretien validées",
            "validee": preuves_validees,
            "detail": f"Socle probant validé ({nb_pieces_cochees}/{len(PIECES_PROBANTES_ATTENDUES)} pièces cochées)" if preuves_validees else "Preuves ou cohérence à compléter",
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

    diagnostic_7_leviers = construire_diagnostic_7_leviers(dossier, score_ajuste)
    diagnostic_texte = str(dossier.get("diagnostic_editable") or "").strip() or texte_diagnostic_par_defaut(dossier, score_ajuste)

    recommandations = construire_recommandations_structurees(dossier, score_ajuste)
    recommandations_texte = str(dossier.get("recommandations_editables") or "").strip() or texte_recommandations_par_defaut(dossier, score_ajuste)

    points_forts: List[str] = []
    points_faibles: List[str] = []
    red_flags: List[str] = []
    zones_risques: List[Dict[str, str]] = []

    if score_ok:
        points_forts.append(f"Note pondérée de {score_ajuste:.1f}/100 au-dessus du seuil de {SEUIL_POSITIF:.0f}/100.")
    else:
        points_faibles.append(f"Note pondérée de {score_ajuste:.1f}/100 sous le seuil positif de {SEUIL_POSITIF:.0f}/100 ({detail_score['explication']}).")

    if preuves_validees and nb_pieces_cochees >= 2:
        points_forts.append(f"Socle probant étayé avec {nb_pieces_cochees}/{len(PIECES_PROBANTES_ATTENDUES)} catégories de pièces cochées.")
    else:
        points_faibles.append(f"Socle probant à consolider ({nb_pieces_cochees}/{len(PIECES_PROBANTES_ATTENDUES)} catégories de pièces cochées).")

    if stress_ia_pct < 20.0:
        points_forts.append(f"Exposition IA contenue à {stress_ia_pct:.0f} % sur le cœur d'activité.")
    else:
        points_faibles.append(f"Exposition IA élevée ({stress_ia_pct:.0f} %) nécessitant un plan d'adaptation.")

    if typologie == "ESS":
        if falaise_ess:
            red_flags.append(
                "Falaise budgétaire ESS signalée"
                + (f" à {dossier.get('falaise_horizon_mois', 0)} mois" if dossier.get("falaise_horizon_mois") else "")
                + (f" ({justif_falaise})" if justif_falaise else ".")
            )
        else:
            points_forts.append("Pas de falaise budgétaire ESS non couverte identifiée à ce stade.")
    else:
        if decote_ca_pct > 20.0:
            red_flags.append(f"Décote d'activité PME élevée ({decote_ca_pct:.0f} %) traduisant une forte incertitude commerciale.")
        else:
            points_forts.append(f"Décote d'activité PME maîtrisée à {decote_ca_pct:.0f} % (sous la limite de 20 %).")

    if nb_bloquantes > 0:
        red_flags.append(f"{nb_bloquantes} alerte(s) bloquante(s) / Red Flag(s) ouverte(s) empêchant un statut « Positif » plein.")

    if nb_mineurs > 0:
        points_faibles.append(f"{nb_mineurs} point(s) d'attention mineur(s) à encadrer dans le suivi.")

    if not red_flags:
        red_flags.append("Aucun Red Flag bloquant relevé sur le dossier à ce stade.")

    if not score_ok:
        zones_risques.append({
            "zone": "Niveau global du dossier",
            "gravite": "Élevé",
            "constat": f"Note pondérée de {score_ajuste:.1f}/100, sous le seuil positif de {SEUIL_POSITIF:.0f}/100 ({ecart_seuil:+.1f} pt).",
        })
    if not condition_typologie_ok:
        if typologie == "ESS":
            zones_risques.append({
                "zone": "Falaise budgétaire & soutenabilité ESS",
                "gravite": "Élevé",
                "constat": justif_falaise or "Échéance de convention ou de financement non sécurisée à court terme.",
            })
        else:
            zones_risques.append({
                "zone": "Marché, concurrence & hypothèses PME",
                "gravite": "Élevé",
                "constat": justif_decote or f"Décote d'activité de {decote_ca_pct:.0f} % reflétant une sensibilité commerciale ou concurrentielle.",
            })
    if risque_ia_eleve:
        zones_risques.append({
            "zone": "Exposition & impact IA",
            "gravite": "Élevé",
            "constat": justif_ia or f"Niveau de stress IA de {stress_ia_pct:.0f} % impactant l'offre, les tarifs ou les processus.",
        })
    if not preuves_validees:
        zones_risques.append({
            "zone": "Fiabilité des preuves & cohérence d'entretien",
            "gravite": "Élevé",
            "constat": "Pièces justificatives datées manquantes ou écarts non levés avec les déclarations d'entretien.",
        })
    if nb_mineurs > 0 and not zones_risques:
        zones_risques.append({
            "zone": "Points de vigilance secondaires",
            "gravite": "Modéré",
            "constat": f"{nb_mineurs} point(s) mineur(s) relevé(s) sans bloquer le seuil de {SEUIL_POSITIF:.0f}/100.",
        })
    if not zones_risques:
        zones_risques.append({
            "zone": "Synthèse des risques",
            "gravite": "Faible",
            "constat": f"Aucune alerte bloquante ni zone de risque critique au-dessus du seuil de {SEUIL_POSITIF:.0f}/100.",
        })

    radar = construire_donnees_radar(dossier, score_ajuste)
    radar_lecture = " ; ".join(
        f"{axe} : pondérée {vp:.0f}/100 vs a priori {va:.0f}/100 (seuil {SEUIL_POSITIF:.0f})"
        for axe, vp, va in zip(radar["axes"], radar["valeurs_ponderees"], radar["valeurs_a_priori"])
    )
    forts_txt = " ; ".join(points_forts) if points_forts else "Points forts à préciser."
    faibles_txt = " ; ".join(points_faibles) if points_faibles else "Aucun point faible majeur isolé."
    red_flags_txt = " ; ".join(red_flags)
    suite_txt = str(dossier.get("condition_suite") or "").strip() or "Assurer le suivi des engagements lors du prochain point d'étape."

    avis_genere = (
        f"{NOM_SOLUTION} — AVIS EXPERT (EN AMONT DU COMITÉ) — {nom_cible} ({typologie})\n"
        f"{SIGNATURE_SOLUTION}\n"
        f"Note pondérée et orientation d'avis expert (seuil positif : {SEUIL_POSITIF:.0f}/100) : "
        f"Note pondérée de {score_ajuste:.1f}/100 ({ecart_seuil:+.1f} pt vs le seuil de {SEUIL_POSITIF:.0f}/100), "
        f"orientation « {statut} ».\n"
        f"Précision méthodologique : {detail_score['explication']}\n\n"
        f"Toile d'araignée (A priori déclaratif / Seuil 65 % / Note pondérée) : {radar_lecture}.\n\n"
        f"Diagnostic opérationnel :\n{diagnostic_texte}\n\n"
        f"Points forts : {forts_txt}\n\n"
        f"Points faibles : {faibles_txt}\n\n"
        f"Red Flags : {red_flags_txt}\n\n"
        f"Recommandations et conséquences si non suivies :\n{recommandations_texte}\n\n"
        f"Suite : {suite_txt}\n\n"
        f"{MENTION_IDENTITE}"
    )

    avis_redige = str(dossier.get("avis_editable") or "").strip() or avis_genere

    return {
        "score_ajuste": score_ajuste,
        "detail_score": detail_score,
        "ecart_seuil": ecart_seuil,
        "statut": statut,
        "niveau": niveau,
        "conditions_liste": conditions_liste,
        "diagnostic_7_leviers": diagnostic_7_leviers,
        "diagnostic_texte": diagnostic_texte,
        "points_forts": points_forts,
        "points_faibles": points_faibles,
        "red_flags": red_flags,
        "zones_risques": zones_risques,
        "recommandations": recommandations,
        "recommandations_texte": recommandations_texte,
        "radar": radar,
        "avis_genere": avis_genere,
        "avis_redige": avis_redige,
    }


def build_radar_svg(radar: Dict[str, Any]) -> str:
    """Génère le SVG de la toile d'araignée avec 3 courbes : A priori (déclaratif), Seuil 65 % et Note pondérée."""
    axes = radar["axes"]
    val_apriori = radar["valeurs_a_priori"]
    val_pond = radar["valeurs_ponderees"]
    seuil = radar["seuil_reference"]

    cx, cy, r_max = 285, 195, 105
    n = len(axes)
    pts_apriori: List[str] = []
    pts_pond: List[str] = []
    pts_seuil: List[str] = []
    elements_svg: List[str] = []

    for r_frac in (0.25, 0.5, 0.65, 1.0):
        pts_ring = []
        for i in range(n):
            ang = -math.pi / 2 + (2 * math.pi * i / n)
            rr = r_max * r_frac
            pts_ring.append(f"{cx + rr * math.cos(ang):.1f},{cy + rr * math.sin(ang):.1f}")
        is_seuil = abs(r_frac - 0.65) < 0.01
        dash = ' stroke-dasharray="4,3"' if is_seuil else ""
        stroke_col = "#d97706" if is_seuil else "#e2e8f0"
        sw = "1.5" if is_seuil else "1.0"
        elements_svg.append(
            f'<polygon points="{" ".join(pts_ring)}" fill="none" stroke="{stroke_col}" stroke-width="{sw}"{dash} />'
        )

    for i, axe in enumerate(axes):
        angle = -math.pi / 2 + (2 * math.pi * i / n)
        ra = (max(0.0, min(100.0, val_apriori[i])) / 100.0) * r_max
        rp = (max(0.0, min(100.0, val_pond[i])) / 100.0) * r_max
        rs = (max(0.0, min(100.0, seuil[i])) / 100.0) * r_max

        ax_p, ay_p = cx + ra * math.cos(angle), cy + ra * math.sin(angle)
        px_p, py_p = cx + rp * math.cos(angle), cy + rp * math.sin(angle)
        sx_p, sy_p = cx + rs * math.cos(angle), cy + rs * math.sin(angle)
        ex, ey = cx + r_max * math.cos(angle), cy + r_max * math.sin(angle)
        lx, ly = cx + (r_max + 24) * math.cos(angle), cy + (r_max + 24) * math.sin(angle)

        cos_a = math.cos(angle)
        if cos_a > 0.25:
            anchor = "start"
            lx += 4
        elif cos_a < -0.25:
            anchor = "end"
            lx -= 4
        else:
            anchor = "middle"

        pts_apriori.append(f"{ax_p:.1f},{ay_p:.1f}")
        pts_pond.append(f"{px_p:.1f},{py_p:.1f}")
        pts_seuil.append(f"{sx_p:.1f},{sy_p:.1f}")

        elements_svg.append(
            f'<line x1="{cx}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#cbd5e1" stroke-width="1" />'
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="10.5" font-weight="600" text-anchor="{anchor}" fill="#0f172a">'
            f'{html.escape(axe)} (P:{val_pond[i]:.0f} / AP:{val_apriori[i]:.0f})</text>'
        )

    legende_svg = (
        '<text x="16" y="20" font-size="10.5" fill="#64748b">— A priori (déclaratif)</text>'
        '<text x="165" y="20" font-size="10.5" fill="#d97706">- - Seuil attendu (65 %)</text>'
        '<text x="325" y="20" font-size="10.5" fill="#1d4ed8" font-weight="700">— Note pondérée (preuves + marché + auditeur)</text>'
    )

    return (
        f'<svg viewBox="0 0 570 390" width="100%" height="375" xmlns="http://www.w3.org/2000/svg">'
        f'{legende_svg}'
        f'{"".join(elements_svg)}'
        f'<polygon points="{" ".join(pts_seuil)}" fill="none" stroke="#d97706" stroke-width="1.5" stroke-dasharray="5,3" />'
        f'<polygon points="{" ".join(pts_apriori)}" fill="rgba(100, 116, 139, 0.10)" stroke="#64748b" stroke-width="1.5" stroke-dasharray="2,2" />'
        f'<polygon points="{" ".join(pts_pond)}" fill="rgba(29, 78, 216, 0.22)" stroke="#1d4ed8" stroke-width="2.2" />'
        f'</svg>'
    )


def render_toile_araignee(radar: Dict[str, Any], nom_cible: str) -> None:
    """Affiche la toile d'araignée avec A priori (déclaratif), Seuil 65 % et Note pondérée."""
    axes = radar["axes"]
    val_apriori = radar["valeurs_a_priori"]
    val_pond = radar["valeurs_ponderees"]
    seuil = radar["seuil_reference"]

    if go is not None:
        fig = go.Figure()
        fig.add_trace(
            go.Scatterpolar(
                r=val_apriori + [val_apriori[0]],
                theta=axes + [axes[0]],
                fill="none",
                name="A priori (déclaratif)",
                line=dict(color="#64748b", dash="dot"),
            )
        )
        fig.add_trace(
            go.Scatterpolar(
                r=seuil + [seuil[0]],
                theta=axes + [axes[0]],
                fill="none",
                name="Seuil attendu (65 %)",
                line=dict(color="#d97706", dash="dash"),
            )
        )
        fig.add_trace(
            go.Scatterpolar(
                r=val_pond + [val_pond[0]],
                theta=axes + [axes[0]],
                fill="toself",
                name=f"Note pondérée ({nom_cible})",
                line=dict(color="#1d4ed8"),
            )
        )
        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            showlegend=True,
            height=410,
            margin=dict(l=65, r=65, t=40, b=40),
        )
        st.plotly_chart(fig, use_container_width=True)
        return

    st.markdown(build_radar_svg(radar), unsafe_allow_html=True)


def build_tbi_ru_html(dossier: Dict[str, Any], bilan: Dict[str, Any]) -> str:
    """Génère un document TBI-RU qualitatif et imprimable (enregistrer en PDF depuis le navigateur)."""
    nom = html.escape(str(dossier.get("nom_cible", "Dossier")))
    typo = html.escape(str(dossier.get("typologie", "PME")))
    naf = html.escape(str(dossier.get("code_naf", "")))
    cp = html.escape(str(dossier.get("code_postal", "")))
    montant = float(dossier.get("montant_ke", 0.0))

    score = float(bilan["score_ajuste"])
    ecart = float(bilan["ecart_seuil"])
    statut = html.escape(str(bilan["statut"]))
    explication_note = html.escape(str(bilan["detail_score"]["explication"]))

    conditions_html = "".join(
        f"<li><strong>{'✔' if c['validee'] else '✘'} {html.escape(c['libelle'])}</strong> — {html.escape(c['detail'])}</li>"
        for c in bilan["conditions_liste"]
    )
    forts_html = "".join(f"<li>{html.escape(pf)}</li>" for pf in bilan["points_forts"])
    faibles_html = "".join(f"<li>{html.escape(pfa)}</li>" for pfa in bilan["points_faibles"])
    red_flags_html = "".join(f"<li>{html.escape(rf)}</li>" for rf in bilan["red_flags"])

    diag_html = "<br>".join(
        html.escape(ligne) for ligne in str(bilan["diagnostic_texte"]).splitlines() if ligne.strip()
    )
    recos_html = "<br>".join(
        html.escape(ligne) for ligne in str(bilan["recommandations_texte"]).splitlines() if ligne.strip()
    )
    avis_html = "<br><br>".join(
        html.escape(bloc).replace("\n", "<br>")
        for bloc in str(bilan["avis_redige"]).split("\n\n")
    )
    radar_svg = build_radar_svg(bilan["radar"])

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>TBI-RU {html.escape(NOM_SOLUTION)} — {nom}</title>
<style>
  @page {{ size: A4; margin: 14mm; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; margin: 0; padding: 24px; background: #ffffff; font-size: 12px; line-height: 1.45; }}
  .header {{ display: flex; justify-content: space-between; align-items: center; gap: 16px; background: linear-gradient(120deg, #0f294a 0%, #1d4ed8 58%, #2563eb 100%); color: #ffffff; border-radius: 10px; padding: 16px 20px; margin-bottom: 16px; }}
  .brand {{ font-size: 10.5px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #bfdbfe; }}
  .tagline {{ font-size: 11.5px; font-style: italic; color: #eff6ff; margin-top: 2px; }}
  h1 {{ margin: 4px 0 6px 0; font-size: 20px; color: #ffffff; }}
  .meta {{ color: #dbeafe; font-size: 12px; }}
  .badge {{ background: rgba(255,255,255,0.16); color: #ffffff; border: 1px solid rgba(255,255,255,0.35); border-radius: 8px; padding: 10px 14px; text-align: right; min-width: 170px; }}
  .score-big {{ font-size: 24px; font-weight: 800; line-height: 1.1; }}
  .statut-txt {{ font-weight: 700; margin-top: 4px; font-size: 12px; }}
  .note-expl {{ font-size: 11px; color: #334155; background: #f1f5f9; padding: 7px 10px; border-radius: 6px; margin-bottom: 14px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
  .box {{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px 14px; background: #f8fafc; }}
  .box h2 {{ margin: 0 0 8px 0; font-size: 13px; text-transform: uppercase; letter-spacing: 0.04em; color: #1e3a8a; border-bottom: 1px solid #e2e8f0; padding-bottom: 5px; }}
  ul {{ margin: 6px 0 0 18px; padding: 0; }}
  li {{ margin-bottom: 5px; }}
  .avis-box {{ border: 1px solid #94a3b8; border-radius: 8px; padding: 14px; background: #ffffff; }}
  .footer {{ margin-top: 18px; padding-top: 10px; border-top: 1px solid #e2e8f0; font-size: 10.5px; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <div class="brand">{html.escape(NOM_SOLUTION)} • Tableau de Bord de l'Investisseur à Renseignement Unique (TBI-RU) • Avis Expert</div>
      <h1>{nom} <span style="font-weight:400; color:#dbeafe;">({typo})</span></h1>
      <div class="tagline">{html.escape(SIGNATURE_SOLUTION)}</div>
      <div class="meta">Code NAF : <strong>{naf}</strong> • Code postal : <strong>{cp}</strong> • Opération : <strong>{montant:.0f} k€</strong> • Seuil positif : <strong>{SEUIL_POSITIF:.0f}/100</strong></div>
    </div>
    <div class="badge">
      <div class="score-big">{score:.1f} / 100</div>
      <div>Écart seuil : <strong>{ecart:+.1f} pt</strong></div>
      <div class="statut-txt">Avis expert : {statut}</div>
    </div>
  </div>

  <div class="note-expl">{explication_note}</div>

  <div class="grid-2">
    <div class="box">
      <h2>Toile d'araignée &amp; conditions (seuil 65/100)</h2>
      {radar_svg}
      <ul>{conditions_html}</ul>
    </div>
    <div class="box">
      <h2>Points forts, vigilance &amp; Red Flags</h2>
      <div><strong>Points forts :</strong><ul>{forts_html}</ul></div>
      <div style="margin-top:8px;"><strong>Points faibles :</strong><ul>{faibles_html}</ul></div>
      <div style="margin-top:8px;"><strong>Red Flags :</strong><ul>{red_flags_html}</ul></div>
    </div>
  </div>

  <div class="box" style="margin-bottom:16px; background:#ffffff;">
    <h2>Diagnostic opérationnel</h2>
    <div>{diag_html}</div>
  </div>

  <div class="box" style="margin-bottom:16px; background:#ffffff;">
    <h2>Recommandations et conséquences en cas de non-suivi</h2>
    <div>{recos_html}</div>
  </div>

  <div class="avis-box">
    <h2 style="margin:0 0 8px 0; font-size:13px; text-transform:uppercase; color:#1e3a8a;">Avis expert rédigé</h2>
    <div>{avis_html}</div>
  </div>

  <div class="footer">
    <span>{html.escape(MENTION_IDENTITE)} • Généré le {date.today().isoformat()}</span>
    <span>Astuce : ouvrir le fichier HTML et faire Imprimer → Enregistrer au format PDF pour un rendu A4.</span>
  </div>
</body>
</html>"""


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
                "note_demande": float(r.get("note_demande") or 72.0),
                "note_concurrence": float(r.get("note_concurrence") or 70.0),
                "note_barrieres": float(r.get("note_barrieres") or 70.0),
                "note_trajectoire": float(r.get("note_trajectoire") or 70.0),
                "decote_ca_pct": float(r.get("decote_ca_pct") or 10.0),
                "stress_ia_pct": float(r.get("stress_ia_pct") or 10.0),
                "justif_decote_ca": str(r.get("justif_decote_ca") or ""),
                "justif_stress_ia": str(r.get("justif_stress_ia") or ""),
                "analyse_ia_detail": str(r.get("analyse_ia_detail") or ""),
                "falaise_budgetaire_active": bool(r.get("falaise_budgetaire_active", False)),
                "falaise_horizon_mois": int(r.get("falaise_horizon_mois") or 0),
                "falaise_montant_ke": float(r.get("falaise_montant_ke") or 0.0),
                "falaise_plan_relais": str(r.get("falaise_plan_relais") or ""),
                "justif_falaise_ess": str(r.get("justif_falaise_ess") or ""),
                "nb_alertes_bloquantes": int(r.get("nb_alertes_bloquantes") or 0),
                "nb_points_mineurs": int(r.get("nb_points_mineurs") or 0),
                "preuves_validees": bool(r.get("preuves_validees", True)),
                "pieces_probantes": r.get("pieces_probantes") if isinstance(r.get("pieces_probantes"), dict) else {},
                "resume_marche_ia": str(r.get("resume_marche_ia") or ""),
                "resume_preuves_entretien": str(r.get("resume_preuves_entretien") or ""),
                "condition_suite": str(r.get("condition_suite") or ""),
                "diagnostic_editable": str(r.get("diagnostic_editable") or ""),
                "recommandations_editables": str(r.get("recommandations_editables") or ""),
                "avis_editable": str(r.get("avis_editable") or ""),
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
        "note_synthese": bilan["avis_redige"],
        "updated_at": datetime.utcnow().isoformat(),
    }
    try:
        client.table("market_audits").upsert(payload).execute()
        return True
    except Exception:
        return False


def build_excel_export(dossier: Dict[str, Any], bilan: Dict[str, Any]) -> bytes:
    """Génère un classeur Excel (.xlsx) contenant la synthèse, le diagnostic, les recommandations et l'avis expert."""
    output = io.BytesIO()
    df_synthese = pd.DataFrame([{
        "Solution": NOM_SOLUTION,
        "Dossier": dossier["nom_cible"],
        "Typologie": dossier["typologie"],
        "Note pondérée (/100)": bilan["score_ajuste"],
        "Explication calcul note": bilan["detail_score"]["explication"],
        "Seuil positif (/100)": SEUIL_POSITIF,
        "Écart au seuil": bilan["ecart_seuil"],
        "Avis expert": bilan["statut"],
        "Décote CA (%)": dossier["decote_ca_pct"],
        "Justification décote CA": dossier.get("justif_decote_ca", ""),
        "Stress IA (%)": dossier["stress_ia_pct"],
        "Justification stress IA": dossier.get("justif_stress_ia", ""),
        "Falaise budgétaire": "Oui" if dossier.get("falaise_budgetaire_active") else "Non",
        "Red Flags / Alertes bloquantes": dossier["nb_alertes_bloquantes"],
        "Points mineurs": dossier["nb_points_mineurs"],
    }])
    df_diag = pd.DataFrame([{"Diagnostic opérationnel": bilan["diagnostic_texte"]}])
    df_recos = pd.DataFrame([{"Recommandations et conséquences": bilan["recommandations_texte"]}])
    df_avis = pd.DataFrame([{"Avis expert rédigé": bilan["avis_redige"]}])

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_synthese.to_excel(writer, sheet_name="Synthese_Avis_Expert", index=False)
        df_diag.to_excel(writer, sheet_name="Diagnostic_Operationnel", index=False)
        df_recos.to_excel(writer, sheet_name="Recommandations", index=False)
        df_avis.to_excel(writer, sheet_name="Avis_Expert_Redige", index=False)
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
    """Affiche la barre latérale avec l'identité Archétype Audit, Supabase et la navigation."""
    sb = init_supabase_client()
    st.sidebar.title(NOM_SOLUTION)
    st.sidebar.caption(SIGNATURE_SOLUTION)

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
            nom = st.text_input("Nom de la structure cible", placeholder="Ex. SAS Atelier Bretagne")
            typo = st.selectbox("Typologie", options=["PME", "ESS"])
            cp = st.text_input("Code postal", value="35000")
            naf = st.text_input("Code NAF", value="71.12B" if typo == "PME" else "88.99B")
            montant = st.number_input("Montant de l'opération (k€)", min_value=10.0, value=850.0, step=10.0)
            submitted = st.form_submit_button("Créer le dossier")
            if submitted and nom.strip():
                new_id = f"dossier-{len(dossiers) + 1}-{int(datetime.utcnow().timestamp())}"
                temp_d = {
                    "id": new_id,
                    "nom_cible": nom.strip(),
                    "typologie": typo,
                    "code_postal": cp.strip() or "35000",
                    "code_naf": naf.strip() or "71.12B",
                    "montant_ke": float(montant),
                    "score_brut": 72.0,
                    "note_demande": 72.0,
                    "note_concurrence": 70.0,
                    "note_barrieres": 70.0,
                    "note_trajectoire": 72.0,
                    "preuves_validees": True,
                    "falaise_budgetaire_active": False,
                    "falaise_horizon_mois": 0,
                    "falaise_montant_ke": 0.0,
                    "falaise_plan_relais": "",
                    "justif_falaise_ess": "",
                    "analyse_ia_detail": "",
                    "pieces_probantes": {},
                    "diagnostic_editable": "",
                    "recommandations_editables": "",
                    "avis_editable": "",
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
                    "resume_marche_ia": "",
                    "resume_preuves_entretien": "",
                    "condition_suite": "",
                })
                st.session_state.dossiers.append(temp_d)
                st.session_state.active_dossier_id = new_id
                st.rerun()

    st.sidebar.divider()
    st.sidebar.caption(MENTION_IDENTITE)
    return vue


def render_vue_questionnaire(dossier: Dict[str, Any]) -> None:
    """Affiche le questionnaire dirigeant (Q-01 à Q-10)."""
    render_bandeau_bleu(dossier)
    bloc_fiabilite_domaine(
        titre="Entretien dirigeant (Q-01 à Q-10)",
        sources="Entretien structuré avec le dirigeant ou le responsable, confronté aux repères sectoriels/territoriaux et aux pièces datées.",
        criteres="Précision des faits déclarés, distinction entre promesses et engagements signés, et cohérence avec les preuves.",
        modulation="Les réponses orientent les suggestions initiales et alimentent la lecture de chaque question dans l'onglet Alertes & Arbitrage, sans jamais remplacer la vérification formelle.",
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

    if st.button("Enregistrer les notes d'entretien"):
        dossier["entretiens"] = reponses
        st.success("Notes d'entretien enregistrées sur le dossier actif.")


def render_vue_dossiers() -> None:
    """Affiche le tableau récapitulatif des dossiers et leur position face au seuil de 65/100."""
    st.markdown(
        f'<div style="background: linear-gradient(120deg, #0f294a 0%, #1d4ed8 58%, #2563eb 100%); '
        f'color: #ffffff; padding: 18px 22px; border-radius: 12px; margin-bottom: 16px; '
        f'box-shadow: 0 6px 18px rgba(15, 41, 74, 0.16);">'
        f'<div style="font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #bfdbfe;">'
        f'{html.escape(NOM_SOLUTION)} • PORTEFEUILLE DES DOSSIERS</div>'
        f'<div style="font-size: 22px; font-weight: 800; margin: 4px 0;">Portefeuille des dossiers d\'audit</div>'
        f'<div style="font-size: 12px; font-style: italic; color: #eff6ff;">{html.escape(SIGNATURE_SOLUTION)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    bloc_fiabilite_domaine(
        titre="Portefeuille et seuil de référence (65 / 100)",
        sources="Données de base des dossiers (typologie, code NAF, montant), réglages d'audit et évaluations enregistrées.",
        criteres="Note pondérée sur 100 (non une moyenne simple des 5 domaines), écart au seuil de 65/100 et respect des conditions cumulatives.",
        modulation="Le tableau reflète les réglages et arbitrages propres à chaque dossier ; une note supérieure ou égale à 65/100 n'emporte pas un avis expert « Positif » plein si un Red Flag ou une condition bloquante reste ouverte.",
        expanded=True,
    )

    rows = []
    for d in st.session_state.dossiers:
        bilan = evaluer_dossier_complet(d)
        rows.append({
            "Dossier": d["nom_cible"],
            "Typologie": d["typologie"],
            "Code NAF": d["code_naf"],
            "Note pondérée (/100)": bilan["score_ajuste"],
            "Seuil positif": SEUIL_POSITIF,
            "Écart vs 65": bilan["ecart_seuil"],
            "Avis expert": bilan["statut"],
            "Décote CA (%)": d["decote_ca_pct"],
            "Stress IA (%)": d["stress_ia_pct"],
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)


def render_vue_audit(dossier: Dict[str, Any]) -> None:
    """Affiche les 5 domaines d'audit détaillés, la toile d'araignée à 3 courbes et l'avis expert rédigé."""
    typo = str(dossier.get("typologie", "PME")).upper().strip()
    suggestions = suggerer_pourcentages_initiaux(dossier)
    obs = observations_bases_souveraines(dossier)
    pieces = normaliser_pieces_dossier(dossier)
    bilan_en_tete = evaluer_dossier_complet(dossier)

    render_bandeau_bleu(dossier, bilan_en_tete)
    st.caption(
        f"Suggestions auto : décote CA {suggestions['decote_ca_suggeree']:.0f} %, stress IA {suggestions['stress_ia_suggere']:.0f} %"
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "1. Marché / Territoire",
        "2. Preuves & Décote CA",
        "3. IA & Falaise budgétaire",
        "4. Alertes & Arbitrage",
        "5. Synthèse, Radar & Avis Expert",
    ])

    with tab1:
        bloc_fiabilite_domaine(
            titre="1. Marché ou territoire (INSEE, DARES, DREES, Céreq, France Compétences)",
            sources="Bases souveraines (INSEE, DARES, DREES, Céreq, France Compétences), code NAF, zone d'implantation, typologie (PME/ESS) et entretien (Q-01, Q-02, Q-08).",
            criteres="Réalité de la demande sur la zone, intensité concurrentielle, barrières à l'entrée (agréments, normes, modèles) et cohérence de la trajectoire visée ou de l'ancrage local.",
            modulation="Les observations issues des bases éclairent chaque critère ; vous notez chaque critère, ajustez le score brut et rédigez votre analyse librement.",
            expanded=True,
        )

        st.markdown("#### Observations des bases souveraines par critère d'évaluation")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            st.markdown("**Réalité de la demande sur la zone**")
            st.caption(obs["demande"])
            dossier["note_demande"] = st.slider(
                "Note — Demande sur la zone (/100)",
                0.0, 100.0, float(dossier.get("note_demande", 72.0)), 1.0, key=f"nd_{dossier['id']}"
            )

            st.markdown("**Barrières à l'entrée (agréments, normes, modèles)**")
            st.caption(obs["barrieres"])
            dossier["note_barrieres"] = st.slider(
                "Note — Barrières à l'entrée (/100)",
                0.0, 100.0, float(dossier.get("note_barrieres", 70.0)), 1.0, key=f"nb_{dossier['id']}"
            )

        with col_m2:
            st.markdown("**Intensité concurrentielle**")
            st.caption(obs["concurrence"])
            dossier["note_concurrence"] = st.slider(
                "Note — Intensité concurrentielle (/100)",
                0.0, 100.0, float(dossier.get("note_concurrence", 70.0)), 1.0, key=f"nc_{dossier['id']}"
            )

            st.markdown("**Cohérence de la trajectoire visée ou de l'ancrage local**")
            st.caption(obs["trajectoire"])
            dossier["note_trajectoire"] = st.slider(
                "Note — Trajectoire / ancrage local (/100)",
                0.0, 100.0, float(dossier.get("note_trajectoire", 72.0)), 1.0, key=f"nt_{dossier['id']}"
            )

        moyenne_4_criteres = round(
            (
                float(dossier["note_demande"])
                + float(dossier["note_concurrence"])
                + float(dossier["note_barrieres"])
                + float(dossier["note_trajectoire"])
            ) / 4.0,
            1,
        )
        c_a, c_b, c_c = st.columns(3)
        with c_a:
            dossier["typologie"] = st.selectbox(
                "Typologie", options=["PME", "ESS"], index=0 if typo == "PME" else 1, key=f"ty_{dossier['id']}"
            )
        with c_b:
            dossier["code_naf"] = st.text_input("Code NAF", value=str(dossier.get("code_naf", "71.12B")), key=f"naf_{dossier['id']}")
        with c_c:
            st.metric("Moyenne des 4 critères marché", f"{moyenne_4_criteres:.1f} / 100")

        dossier["score_brut"] = st.slider(
            "Score brut retenu pour le dossier (/100) (modifiable librement)",
            min_value=0.0,
            max_value=100.0,
            value=float(dossier.get("score_brut", moyenne_4_criteres)),
            step=1.0,
            key=f"sb_{dossier['id']}",
        )
        dossier["resume_marche_ia"] = st.text_area(
            "Synthèse rédigée Marché / Territoire (modifiable librement)",
            value=str(dossier.get("resume_marche_ia", "")),
            height=105,
            key=f"rm_{dossier['id']}",
        )

    with tab2:
        bloc_fiabilite_domaine(
            titre="2. Pièces probantes formelles vs déclaratif & Décote d'activité (%)",
            sources="Pièces probantes cochées et datées du dossier, réponses d'entretien (Q-01, Q-03, Q-05, Q-06), code NAF et typologie.",
            criteres="Présence et date des pièces probantes face aux affirmations déclaratives, part d'engagements fermes et maîtrise de la décote CA (%).",
            modulation="Cochez et datez chaque pièce reçue pour confronter le formel au déclaratif ; modulez ou modérez ensuite la décote (%) et sa justification.",
            expanded=True,
        )

        st.markdown("#### Contrôle des pièces probantes attendues (parallèle déclaratif / formel)")
        for p in PIECES_PROBANTES_ATTENDUES:
            pid = p["id"]
            item = pieces[pid]
            with st.container(border=True):
                col_c1, col_c2 = st.columns([2, 1])
                with col_c1:
                    item["cochee"] = st.checkbox(
                        f"**{p['label']}**",
                        value=bool(item["cochee"]),
                        key=f"chk_{dossier['id']}_{pid}",
                    )
                    st.caption(p["attentes"])
                with col_c2:
                    item["date_piece"] = st.text_input(
                        "Date de la pièce (AAAA-MM-JJ)",
                        value=str(item["date_piece"]),
                        placeholder="2026-11-15",
                        key=f"dt_{dossier['id']}_{pid}",
                    )
                item["commentaire"] = st.text_input(
                    "Confrontation déclaratif vs pièce formelle",
                    value=str(item["commentaire"]),
                    placeholder="Ex. Conforme au déclaratif / écart constaté / pièce non fournie...",
                    key=f"cm_{dossier['id']}_{pid}",
                )
        dossier["pieces_probantes"] = pieces

        dossier["preuves_validees"] = st.checkbox(
            "Socle probant global validé (cohérence pièces datées et entretien)",
            value=bool(dossier.get("preuves_validees", True)),
            key=f"pv_{dossier['id']}",
        )

        st.caption(f"Construction de la suggestion : {suggestions['decomposition_decote']}")
        sug_decote = suggestions["decote_ca_suggeree"]
        if st.button(f"Replacer la décote sur la suggestion auto ({sug_decote:.0f} %)", key=f"rst_d_{dossier['id']}"):
            dossier["decote_ca_pct"] = sug_decote
            dossier["justif_decote_ca"] = texte_par_defaut_curseur("la décote d'activité", sug_decote, sug_decote, dossier)
            st.rerun()

        dossier["decote_ca_pct"] = st.slider(
            f"Décote prudente d'activité / CA (%) — suggestion auto : {sug_decote:.0f} %",
            min_value=0.0,
            max_value=50.0,
            value=float(dossier.get("decote_ca_pct", sug_decote)),
            step=1.0,
            key=f"dc_{dossier['id']}",
        )
        dossier["justif_decote_ca"] = st.text_area(
            "Justification de la décote d'activité (%) et mise en parallèle déclaratif / pièces (modifiable librement)",
            value=str(dossier.get("justif_decote_ca", "")),
            height=95,
            key=f"jd_{dossier['id']}",
        )

    with tab3:
        bloc_fiabilite_domaine(
            titre="3. Deux volets distincts : Exposition IA et Falaise budgétaire / Soutenabilité",
            sources="Repères sectoriels/NAF, réponses d'entretien (Q-04, Q-07, Q-09), budgets, conventions et échéances de financement.",
            criteres="Volet A : sensibilité à l'IA et gains/risques ; Volet B : existence d'une falaise budgétaire (échéance de financement non couverte) ou fragilité du modèle.",
            modulation="Chaque volet est traité séparément avec ses propres paramètres, indicateurs et justifications modifiables par l'auditeur.",
            expanded=True,
        )

        col_ia, col_falaise = st.columns(2)

        with col_ia:
            with st.container(border=True):
                st.markdown("#### Volet A — Exposition & impact IA")
                st.caption(f"Construction de la suggestion IA : {suggestions['decomposition_ia']}")
                sug_ia = suggestions["stress_ia_suggere"]
                if st.button(f"Replacer l'IA sur la suggestion auto ({sug_ia:.0f} %)", key=f"rst_ia_{dossier['id']}"):
                    dossier["stress_ia_pct"] = sug_ia
                    dossier["justif_stress_ia"] = texte_par_defaut_curseur("l'exposition IA", sug_ia, sug_ia, dossier)
                    st.rerun()

                dossier["stress_ia_pct"] = st.slider(
                    f"Niveau de stress / exposition IA (%) — suggestion auto : {sug_ia:.0f} %",
                    min_value=0.0,
                    max_value=50.0,
                    value=float(dossier.get("stress_ia_pct", sug_ia)),
                    step=1.0,
                    key=f"ia_{dossier['id']}",
                )
                dossier["analyse_ia_detail"] = st.text_area(
                    "Infos récupérées sur l'IA (métiers/tâches touchées, gains ou menaces)",
                    value=str(dossier.get("analyse_ia_detail", "")),
                    height=95,
                    key=f"iad_{dossier['id']}",
                )
                dossier["justif_stress_ia"] = st.text_area(
                    "Justification du pourcentage IA (modifiable librement)",
                    value=str(dossier.get("justif_stress_ia", "")),
                    height=85,
                    key=f"jia_{dossier['id']}",
                )

        with col_falaise:
            with st.container(border=True):
                st.markdown("#### Volet B — Falaise budgétaire & soutenabilité")
                dossier["falaise_budgetaire_active"] = st.checkbox(
                    "Falaise budgétaire / dépendance à un financement non sécurisé à échéance",
                    value=bool(dossier.get("falaise_budgetaire_active", False)),
                    key=f"fb_{dossier['id']}",
                )
                dossier["falaise_horizon_mois"] = st.number_input(
                    "Horizon d'échéance / rupture potentielle (en mois)",
                    min_value=0,
                    max_value=60,
                    value=int(dossier.get("falaise_horizon_mois", 0)),
                    step=1,
                    key=f"fhm_{dossier['id']}",
                )
                dossier["falaise_montant_ke"] = st.number_input(
                    "Montant exposé ou à relayer (k€)",
                    min_value=0.0,
                    max_value=10000.0,
                    value=float(dossier.get("falaise_montant_ke", 0.0)),
                    step=5.0,
                    key=f"fmk_{dossier['id']}",
                )
                dossier["falaise_plan_relais"] = st.text_area(
                    "Infos récupérées sur le relais financier / conventions / modèle",
                    value=str(dossier.get("falaise_plan_relais", "")),
                    height=85,
                    key=f"fpr_{dossier['id']}",
                )
                dossier["justif_falaise_ess"] = st.text_area(
                    "Appréciation de la falaise budgétaire / soutenabilité (modifiable librement)",
                    value=str(dossier.get("justif_falaise_ess", "")),
                    height=85,
                    key=f"jfe_{dossier['id']}",
                )

    with tab4:
        bloc_fiabilite_domaine(
            titre="4. Lecture question par question, Red Flags & Arbitrage",
            sources="Réponses Q-01 à Q-10 de l'entretien dirigeant, observations des bases, pièces probantes cochées et constats d'audit.",
            criteres="Détection claire des écarts entre déclaratif et faits, distinction entre Red Flags (alertes bloquantes) et points mineurs.",
            modulation="Les signaux sont présentés question par question avec le déclaratif et la confrontation factuelle ; l'auditeur fixe le nombre de Red Flags bloquants et de points mineurs.",
            expanded=True,
        )

        st.markdown("#### Lecture claire par question (déclaratif vs confrontation & signal)")
        for ligne in suggestions["lignes_q"]:
            with st.container(border=True):
                st.markdown(f"**{ligne['question']}**")
                st.markdown(f"- **Ce qu'a dit le dirigeant :** {ligne['declaratif']}")
                st.markdown(f"- **Confrontation aux faits / bases :** {ligne['confrontation']}")
                st.markdown(f"- **Signal relevé :** {ligne['signal']}")

        col_al1, col_al2 = st.columns(2)
        with col_al1:
            dossier["nb_alertes_bloquantes"] = st.number_input(
                "Nombre de Red Flags / alertes bloquantes",
                min_value=0,
                max_value=10,
                value=int(dossier.get("nb_alertes_bloquantes", 0)),
                step=1,
                key=f"ab_{dossier['id']}",
            )
        with col_al2:
            dossier["nb_points_mineurs"] = st.number_input(
                "Nombre de points d'attention mineurs",
                min_value=0,
                max_value=10,
                value=int(dossier.get("nb_points_mineurs", 0)),
                step=1,
                key=f"pm_{dossier['id']}",
            )

        dossier["condition_suite"] = st.text_area(
            "Conditions, réserves ou prochaines étapes à suivre (modifiable librement)",
            value=str(dossier.get("condition_suite", "")),
            height=90,
            key=f"cs_{dossier['id']}",
        )

    with tab5:
        bilan = evaluer_dossier_complet(dossier)
        bloc_fiabilite_domaine(
            titre="5. Synthèse, Toile d'araignée (3 courbes), Diagnostic opérationnel, Recommandations & Avis Expert",
            sources="Consolidation de la note pondérée (non une moyenne simple des 5 domaines) face au seuil de 65/100, de la toile d'araignée, des zones éditables et des exports.",
            criteres="Atteinte du seuil de 65/100 et conditions cumulatives, lecture cohérente du radar, clarté des points forts/faibles, des Red Flags et des conséquences si non suivies pour l'avis expert.",
            modulation="Chaque rubrique (diagnostic opérationnel, recommandations et avis expert) part d'une base générée mais peut être modifiée ou réécrite intégralement par l'auditeur.",
            expanded=False,
        )

        st.subheader("Note pondérée face au seuil positif (65 / 100) et avis expert")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Note pondérée / 100", f"{bilan['score_ajuste']:.1f} / 100", f"{bilan['ecart_seuil']:+.1f} vs 65")
        with c2:
            st.metric("Avis expert (amont comité)", bilan["statut"])
        with c3:
            st.metric("Red Flags bloquants", str(dossier["nb_alertes_bloquantes"]))

        st.info(
            f"**Pourquoi ce n'est pas une moyenne simple des 5 domaines :** "
            f"{bilan['detail_score']['explication']} "
            f"Les volets preuves, IA/falaise et Red Flags s'appliquent par retenues ciblées afin qu'un point critique "
            f"ne soit pas dilué par de bonnes notes sur d'autres critères."
        )

        banniere = (
            f"**{dossier['nom_cible']} ({dossier['typologie']}) — Avis expert : {bilan['statut']}** "
            f"(Note pondérée : {bilan['score_ajuste']:.1f}/100, écart de {bilan['ecart_seuil']:+.1f} pt au seuil de {SEUIL_POSITIF:.0f}/100)."
        )
        if bilan["niveau"] == "success":
            st.success(banniere)
        elif bilan["niveau"] == "warning":
            st.warning(banniere)
        else:
            st.error(banniere)

        st.markdown("**Conditions cumulatives pour un avis expert « Positif » :**")
        for cond in bilan["conditions_liste"]:
            icone = "✅" if cond["validee"] else "❌"
            st.markdown(f"- {icone} **{cond['libelle']}** — {cond['detail']}")

        st.divider()
        col_rad, col_synth = st.columns([1.2, 1])

        with col_rad:
            st.subheader("Toile d'araignée — A priori vs Seuil 65 % vs Note pondérée")
            render_toile_araignee(bilan["radar"], dossier["nom_cible"])
            for axe, vp, va in zip(
                bilan["radar"]["axes"],
                bilan["radar"]["valeurs_ponderees"],
                bilan["radar"]["valeurs_a_priori"],
            ):
                st.caption(
                    f"• {axe} : **Pondérée {vp:.0f}/100** | A priori {va:.0f}/100 | Seuil {SEUIL_POSITIF:.0f}/100"
                )

        with col_synth:
            st.subheader("Points forts, points faibles & Red Flags")
            st.markdown("**Points forts**")
            for pf in bilan["points_forts"]:
                st.markdown(f"- ✅ {pf}")

            st.markdown("**Points faibles / vigilance**")
            for pfa in bilan["points_faibles"]:
                st.markdown(f"- ⚠️ {pfa}")

            st.markdown("**Red Flags**")
            for rf in bilan["red_flags"]:
                st.markdown(f"- 🚩 {rf}")

        st.divider()
        st.subheader("Diagnostic opérationnel (modifiable ou réécrivable intégralement)")
        if not str(dossier.get("diagnostic_editable") or "").strip():
            dossier["diagnostic_editable"] = texte_diagnostic_par_defaut(dossier, bilan["score_ajuste"])
        col_d_btn, _ = st.columns([1, 3])
        with col_d_btn:
            if st.button("Régénérer la base du diagnostic", key=f"regen_diag_{dossier['id']}"):
                dossier["diagnostic_editable"] = texte_diagnostic_par_defaut(dossier, bilan["score_ajuste"])
                st.rerun()
        dossier["diagnostic_editable"] = st.text_area(
            "Diagnostic opérationnel (secteur, CA, perspectives, concurrence, clients, prix, offre)",
            value=str(dossier.get("diagnostic_editable", "")),
            height=185,
            key=f"diag_area_{dossier['id']}",
        )

        st.divider()
        st.subheader("Recommandations et conséquences si non suivies (modifiable ou réécrivable intégralement)")
        if not str(dossier.get("recommandations_editables") or "").strip():
            dossier["recommandations_editables"] = texte_recommandations_par_defaut(dossier, bilan["score_ajuste"])
        col_r_btn, _ = st.columns([1, 3])
        with col_r_btn:
            if st.button("Régénérer la base des recommandations", key=f"regen_reco_{dossier['id']}"):
                dossier["recommandations_editables"] = texte_recommandations_par_defaut(dossier, bilan["score_ajuste"])
                st.rerun()
        dossier["recommandations_editables"] = st.text_area(
            "Recommandations et conséquences (à court terme et pour l'avis expert)",
            value=str(dossier.get("recommandations_editables", "")),
            height=150,
            key=f"reco_area_{dossier['id']}",
        )

        st.divider()
        st.subheader("Avis expert rédigé (modifiable ou réécrivable intégralement)")
        bilan_maj = evaluer_dossier_complet(dossier)
        if not str(dossier.get("avis_editable") or "").strip():
            dossier["avis_editable"] = bilan_maj["avis_genere"]
        col_a_btn, _ = st.columns([1, 3])
        with col_a_btn:
            if st.button("Régénérer la base de l'avis expert", key=f"regen_avis_{dossier['id']}"):
                dossier["avis_editable"] = bilan_maj["avis_genere"]
                st.rerun()
        dossier["avis_editable"] = st.text_area(
            "Avis expert complet en prose (en amont du comité)",
            value=str(dossier.get("avis_editable", "")),
            height=290,
            key=f"avis_area_{dossier['id']}",
        )

        bilan_export = dict(bilan_maj)
        bilan_export["diagnostic_texte"] = str(dossier.get("diagnostic_editable", ""))
        bilan_export["recommandations_texte"] = str(dossier.get("recommandations_editables", ""))
        bilan_export["avis_redige"] = str(dossier.get("avis_editable", ""))

        col_b1, col_b2, col_b3, col_b4 = st.columns(4)
        with col_b1:
            st.download_button(
                label="Télécharger l'avis expert (.md)",
                data=bilan_export["avis_redige"].encode("utf-8"),
                file_name=f"archetype_audit_avis_{dossier['nom_cible'].lower().replace(' ', '_')}.md",
                mime="text/markdown",
            )
        with col_b2:
            st.download_button(
                label="Exporter Excel (.xlsx)",
                data=build_excel_export(dossier, bilan_export),
                file_name=f"archetype_audit_{dossier['nom_cible'].lower().replace(' ', '_')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        with col_b3:
            st.download_button(
                label="Télécharger TBI-RU (.html)",
                data=build_tbi_ru_html(dossier, bilan_export).encode("utf-8"),
                file_name=f"TBI_RU_Archetype_Audit_{dossier['nom_cible'].lower().replace(' ', '_')}.html",
                mime="text/html",
            )
        with col_b4:
            if st.button("Sauvegarder dans Supabase", key=f"sb_save_{dossier['id']}"):
                sb = init_supabase_client()
                if save_dossier_to_supabase(sb, dossier, bilan_export):
                    st.success("Dossier enregistré dans Supabase.")
                else:
                    st.warning("Supabase non connecté ou table indisponible : conservé en session.")


def main() -> None:
    st.set_page_config(page_title=f"{NOM_SOLUTION} — Avis Expert", page_icon="📊", layout="wide")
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
