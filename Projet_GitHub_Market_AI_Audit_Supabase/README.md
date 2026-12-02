# Market & AI Due Diligence — Dépôt GitHub Indépendant (Streamlit + Supabase)

Plateforme indépendante d'audit de positionnement marché, d'écosystème territorial et d'impact IA pour cabinet de conseil et d'audit.

Conçue comme une brique autonome couvrant **toutes vos missions** (au-delà de la seule CDC) grâce à des **référentiels de pondération dynamiques** :
- **Architecture PME / ETI / SEM (`modules/vue_pme.py`)** :
  1. *Investisseur Institutionnel / Impact Territorial (ex: CDC)*
  2. *Capital-Investissement Privé / M&A (Croissance & Multiple)*
  3. *Banque / Dette Privée (Capacité de remboursement)*
  4. *Diagnostic Stratégique / Retournement / Conseil*
- **Architecture Structures Atypiques de l'ESS (`modules/vue_ess.py`)** :
  1. *Quasi-Fonds Propres & Impact (CDC / Banque des Territoires / Fonds Impact)*
  2. *Accompagnement Stratégique / DLA / Collectivité Locale*
  3. *Financement Solidaire / Bancaire ESS (France Active, Nef, Crédit Coop...)*

## Mise en production en 5 minutes

1. **Supabase** : Créez un nouveau projet Supabase (région UE), ouvrez **SQL Editor**, collez `supabase/01_init_schema.sql` et cliquez sur **Run**.
2. **GitHub** : Créez un nouveau dépôt privé et poussez le contenu décompressé de cette archive à la racine du dépôt.
3. **Streamlit Cloud** : Créez une nouvelle app pointant sur `app.py` et renseignez `SUPABASE_URL`, `SUPABASE_KEY` (et optionnellement `APP_PASSWORD`) dans **Settings -> Secrets**.
