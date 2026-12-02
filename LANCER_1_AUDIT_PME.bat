@echo off
chcp 65001 >nul
echo Lancement de la Plateforme d'Audit CDC - Volet PME / Societes...
python -m streamlit run app_audit_pme.py
pause
