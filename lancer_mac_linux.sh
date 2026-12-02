#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "Choisissez l'application à lancer :"
echo "  1) Plateforme Audit PME / Sociétés classiques"
echo "  2) Plateforme Audit Petites Structures ESS"
read -p "Votre choix (1 ou 2) : " choix
if [ "$choix" = "2" ]; then
    python3 -m streamlit run app_audit_ess.py
else
    python3 -m streamlit run app_audit_pme.py
fi
