# GUIDE D'INSTALLATION ET D'UTILISATION — SUITE PYTHON AUDIT MARCHÉ & IA (CDC)

Cette suite contient **deux applications web locales 100% confidentielles** (aucune donnée client n'est envoyée sur un cloud tiers ; seules les API publiques de l'État français sont interrogées en lecture) :

1. **`app_audit_pme.py`** : Dédiée aux **PME, ETI, SEM et sociétés classiques**.
   - Scan des concurrents par code NAF ou SIREN (`recherche-entreprises.api.gouv.fr` + annonces `BODACC` de procédures collectives).
   - Confrontation des promesses du Business Plan aux médianes **OPALE Banque de France** et aux bilans publiés des concurrents.
   - Calculateur mathématique de **dépréciation temporelle des preuves** (pénalise automatiquement les études de marché trop anciennes ou purement déclaratives).
   - Crash-test **Impact IA** (substitution, déflation sur facturation au temps passé, AI Act) et passerelles chiffrées vers vos outils Financier et RH.

2. **`app_audit_ess.py`** : Dédiée aux **petites structures atypiques de l'ESS** (Associations, SCIC, SCOP, ESUS, SIAE, EA), **quelle que soit leur activité**.
   - **Radar territorial par mots-clés d'objet social** (contourne l'impasse des codes NAF associatifs `94.99Z` en cherchant dans le Répertoire National des Associations RNA, les structures ESS/SIAE et la démographie EPCI via `geo.api.gouv.fr`).
   - **Crash-test de l'Hybridation en trompe-l'œil** : réintègre les locaux prêtés gratuitement et le bénévolat opérationnel pour calculer le vrai coût complet lors du passage à l'échelle financé par la CDC.
   - **Falaise budgétaire & Datation des conventions** : mesure la part exacte des ressources sécurisées à +12 et +24 mois (CPOM, agréments, marchés publics, ventes).
   - **Diagnostic IA "Double Tranchant ESS"** : détecte la menace critique sur les prestations tertiaires d'insertion/handicap tout en valorisant l'allègement administratif sur les réponses aux appels à projets.

---

## Installation rapide (une seule fois sur votre ordinateur)

1. Assurez-vous d'avoir **Python 3.10+** installé sur votre poste (`https://www.python.org/downloads/` — cochez bien *"Add Python to PATH"* à l'installation).
2. Décompressez ce dossier ZIP sur votre ordinateur.
3. Ouvrez un terminal (Invite de commandes / PowerShell sur Windows, Terminal sur Mac) dans ce dossier et installez les librairies nécessaires :
   ```bash
   pip install -r requirements.txt
   ```

## Lancement au quotidien

- **Sous Windows** : Double-cliquez simplement sur **`LANCER_1_AUDIT_PME.bat`** ou **`LANCER_2_AUDIT_ESS.bat`**.
- **Sous Mac / Linux** (ou en ligne de commande) :
  ```bash
  streamlit run app_audit_pme.py
  # ou
  streamlit run app_audit_ess.py
  ```
L'interface s'ouvre automatiquement dans votre navigateur local (`http://localhost:8501`) et vous permet en fin d'audit d'exporter le **classeur Excel Comité (.xlsx)** complet.
