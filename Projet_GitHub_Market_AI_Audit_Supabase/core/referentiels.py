# -*- coding: utf-8 -*-
"""
Référentiels de pondération et de doctrine multi-missions :
Permet d'utiliser la plateforme aussi bien pour la CDC que pour du Private Equity,
de la Dette / Financement bancaire, du M&A / Cession-Acquisition, ou du Conseil / DLA.
"""

REFERENTIELS_PME = {
    "Investisseur Institutionnel / Impact Territorial (ex: CDC)": {
        "description": "Équilibre entre viabilité concurrentielle (investisseur avisé) et utilité stratégique/territoriale long terme.",
        "poids": {"Marché": 0.22, "Concurrence": 0.18, "Traction": 0.22, "Strategie_Impact": 0.15, "Execution": 0.08, "Impact_IA": 0.15},
        "label_pilier4": "Alignement Stratégique, Impact Territorial & Réglementation",
        "seuil_favorable": 76.0,
    },
    "Capital-Investissement Privé / M&A ( Croissance & Multiple )": {
        "description": "Priorité donnée à la scalabilité, au pricing power, aux barrières concurrentielles et au levier d'EBITDA IA.",
        "poids": {"Marché": 0.22, "Concurrence": 0.20, "Traction": 0.25, "Strategie_Impact": 0.05, "Execution": 0.10, "Impact_IA": 0.18},
        "label_pilier4": "Résilience ESG & Conformité Réglementaire",
        "seuil_favorable": 75.0,
    },
    "Banque / Dette Privée ( Capacité de remboursement )": {
        "description": "Priorité à la récurrence contractuelle des flux, la résilience cyclique et l'absence de risque d'obsolescence.",
        "poids": {"Marché": 0.18, "Concurrence": 0.18, "Traction": 0.30, "Strategie_Impact": 0.10, "Execution": 0.10, "Impact_IA": 0.14},
        "label_pilier4": "Conformité Normative & Absence de Dépendance Publique",
        "seuil_favorable": 72.0,
    },
    "Diagnostic Stratégique / retournement / Conseil": {
        "description": "Diagnostic équilibré orienté plan d'action opérationnel, repositionnement commercial et transformation IA.",
        "poids": {"Marché": 0.20, "Concurrence": 0.18, "Traction": 0.20, "Strategie_Impact": 0.10, "Execution": 0.14, "Impact_IA": 0.18},
        "label_pilier4": "Positionnement Réglementaire & RSE",
        "seuil_favorable": 70.0,
    },
}

REFERENTIELS_ESS = {
    "Quasi-Fonds Propres & Impact (CDC / Banque des Territoires / Fonds Impact)": {
        "description": "Passage à l'échelle : vérifie la vérité du coût complet hors aides cachées, le besoin local et l'horizon des conventions.",
        "poids": {"Besoin_Territorial": 0.22, "Verite_Couts": 0.23, "Anti_Falaise": 0.20, "Solvabilite_Marchande": 0.12, "Gouvernance": 0.10, "Impact_IA": 0.13},
        "seuil_favorable": 74.0,
    },
    "Accompagnement Stratégique / DLA / Collectivité Locale": {
        "description": "Consolidation du modèle socio-économique, utilité sociale locale, coopération associative et soulagement des équipes.",
        "poids": {"Besoin_Territorial": 0.26, "Verite_Couts": 0.18, "Anti_Falaise": 0.22, "Solvabilite_Marchande": 0.08, "Gouvernance": 0.14, "Impact_IA": 0.12},
        "seuil_favorable": 68.0,
    },
    "Financement Solidaire / Bancaire ESS (France Active, Nef, Crédit Coop...)": {
        "description": "Sécurisation de la trésorerie pluriannuelle, conventions signées et soutenabilité de l'EBE d'exploitation.",
        "poids": {"Besoin_Territorial": 0.15, "Verite_Couts": 0.25, "Anti_Falaise": 0.28, "Solvabilite_Marchande": 0.12, "Gouvernance": 0.10, "Impact_IA": 0.10},
        "seuil_favorable": 72.0,
    },
}

QUESTIONS_ENTRETIEN = [
    ("Q-01", "Marché / Besoin", "Comment avez-vous quantifié la demande réellement solvable sur votre périmètre géographique ?",
     "Si l'on retire les segments où vous n'avez encore aucun client/bénéficiaire actif aujourd'hui, quel est votre volume immédiat ?",
     "Cite un agrégat national géant sans connaître précisément le bassin local solvable."),
    ("Q-02", "Concurrence / Écosystème", "Pourquoi vos 3 dernières opportunités perdues ont-elles échoué ou choisi un autre acteur ?",
     "Qu'est-ce qui empêche concrètement un acteur existant ou voisin de répliquer votre offre en 18 mois ?",
     "Affirme 'nous n'avons aucun concurrent / équivalent' ou ignore les initiatives locales existantes."),
    ("Q-03", "Traction & Prix", "Comment se sont passées vos dernières revalorisations tarifaires face à la hausse de vos charges ?",
     "Quelle part de votre marge disparaît si vos 2 premiers clients ou financeurs s'arrêtent à échéance ?",
     "N'ose pas activer ses clauses d'indexation ou dépend à >40% d'un seul donneur d'ordre."),
    ("Q-04", "Modèle Éco / Coûts", "Quelles ressources gratuites ou subventionnées aujourd'hui devront être payées au prix fort en doublant de taille ?",
     "Si vos aides d'exploitation ou avantages réglementaires s'arrêtaient dans 2 ans, quel serait votre EBE réel ?",
     "Oublie de budgéter le remplacement des locaux prêtés, du bénévolat ou des aides plafonnées."),
    ("Q-05", "Exécution & Moyens", "Quelle est la mécanique commerciale précise pour atteindre la marche N+2 du Business Plan ?",
     "Quelle part du chiffre d'affaires N+1 est couverte par des contrats fermes signés (hors simples LOI) ?",
     "Confond lettres d'intention / devis envoyés et commandes fermes ; dépend d'un seul homme-clé."),
    ("Q-06", "IA — Substitution", "Quelles briques de votre prestation vos clients pourraient-ils internaliser d'ici 3 ans grâce aux agents IA ?",
     "Un nouvel entrant natif IA pourrait-il délivrer 80% de votre valeur pour la moitié de votre prix ?",
     "Déni total de l'IA sur une activité intellectuelle, administrative ou tertiaire standardisée."),
    ("Q-07", "IA — Facturation", "Comment faites-vous évoluer votre facturation si l'IA divise par deux le temps de production ?",
     "Vos acheteurs commencent-ils à challenger vos devis en jours-hommes ou au temps passé ?",
     "Maintient une facturation horaire/jour-homme sur des tâches fortement accélérées par l'IA."),
    ("Q-08", "IA — Productivité & RH", "Quels outils IA sont déjà en production quotidienne chez vous et avec quel impact sur vos marges ?",
     "Pourquoi vos frais administratifs/support augmentent-ils aussi vite que votre activité dans le Business Plan ?",
     "Effet vitrine ('AI-washing') sans usage réel, ou absence de plan de formation pour les équipes."),
    ("Q-09", "IA — Capital Data", "Quelles données métiers exclusives possédez-vous que vos concurrents n'ont pas ?",
     "Ces données sont-elles centralisées dans une base propre ou dispersées dans des PDF et fichiers Excel ?",
     "Promet une 'IA métier' sans aucune gouvernance ni structuration préalable de la donnée."),
    ("Q-10", "IA — Conformité", "Comment encadrez-vous l'usage d'IA grand public par vos équipes (Shadow AI) et le respect du RGPD / AI Act ?",
     "Quel est votre plan de continuité si votre fournisseur technologique IA double ses prix ou coupe l'accès ?",
     "Données clients/publics sensibles injectées dans des IA gratuites sans charte ni anonymisation."),
]
