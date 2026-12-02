@echo off
chcp 65001 >nul
echo Lancement de la Plateforme d'Audit CDC - Volet Petites Structures ESS...
python -m streamlit run app_audit_ess.py
pause
