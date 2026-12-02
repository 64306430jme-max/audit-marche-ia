# -*- coding: utf-8 -*-
"""
Moteur commun pour les deux plateformes d'audit CDC :
- Connecteurs Open Data France (API Recherche Entreprises data.gouv / INSEE / RNA, API BODACC, API Géo)
- Algorithme de datation et dépréciation temporelle des preuves (loi exponentielle)
- Calcul d'indice de dissonance Déclaratif vs Preuves vs Réalité
- Générateur d'export Excel (.xlsx) formaté pour Comité d'Investissement CDC
"""

import io
import math
from datetime import date, datetime
from typing import Dict, List, Any, Optional
import urllib.parse
import requests
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Barème des tranches d'effectifs INSEE (pour estimer l'ETP moyen quand seul le code tranche est public)
TRANCHES_EFFECTIFS_INSEE = {
    "NN": 0, "00": 0, "01": 1.5, "02": 4.0, "03": 7.5,
    "11": 14.5, "12": 34.5, "21": 74.5, "22": 149.5,
    "31": 224.5, "32": 374.5, "41": 749.5, "42": 1499.5,
    "51": 3499.5, "52": 7499.5, "53": 10000.0
}

FIABILITE_SOURCE = {
    "Déclaratif dirigeant (Oral / Pitch)": 0.35,
    "Document interne non audité (Excel / CRM brut)": 0.65,
    "Étude externe / Benchmark sectoriel": 0.85,
    "Preuve opposable (Contrat signé / Liasse / OPALE BdF / Convention)": 1.00,
}


def calculer_poids_preuve(
    date_piece: date,
    type_source: str,
    demi_vie_mois: float = 24.0,
    date_ref: Optional[date] = None
) -> Dict[str, float]:
    """
    Calcule la valeur probante d'une pièce en croisant sa fiabilité intrinsèque
    et son ancienneté (décroissance exponentielle selon la demi-vie choisie).
    """
    if date_ref is None:
        date_ref = date.today()
    delta_jours = max(0, (date_ref - date_piece).days)
    age_mois = delta_jours / 30.4375

    # Constante lambda telle qu'à age_mois == demi_vie_mois, facteur_temps = 0.50
    # Pour les pièces récentes (< 6 mois), pas de pénalité d'âge (facteur = 1.0)
    if age_mois <= 6.0:
        facteur_temps = 1.0
    else:
        lam = math.log(2) / max(6.0, demi_vie_mois)
        facteur_temps = math.exp(-lam * (age_mois - 6.0))

    fiabilite_base = FIABILITE_SOURCE.get(type_source, 0.50)
    poids_final = round(fiabilite_base * facteur_temps, 3)

    return {
        "age_mois": round(age_mois, 1),
        "fiabilite_base": round(fiabilite_base, 2),
        "facteur_fraicheur": round(facteur_temps, 2),
        "poids_probant": poids_final
    }


def rechercher_entreprise_siren(siren_ou_nom: str, limite: int = 10) -> List[Dict[str, Any]]:
    """
    Interroge gratuitement l'API officielle Recherche d'Entreprises (data.gouv.fr / INSEE / RNE / RNA).
    Fonctionne sans clé API et fonctionne aussi bien pour les PME que pour les associations/ESS.
    """
    q = siren_ou_nom.strip()
    if not q:
        return []
    url = "https://recherche-entreprises.api.gouv.fr/search"
    params = {"q": q, "per_page": min(limite, 25)}
    try:
        resp = requests.get(url, params=params, timeout=8)
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return [_formater_entite_api(r) for r in results]
    except Exception:
        return []


def scanner_ecosysteme_territorial(
    mots_cles: str = "",
    departement: str = "",
    code_postal: str = "",
    activite_principale: str = "",
    uniquement_ess: bool = False,
    inclure_associations: bool = False,
    limite: int = 25
) -> List[Dict[str, Any]]:
    """
    Scanne un territoire (département ou code postal) par code NAF ou par mots-clés
    dans la dénomination / l'objet social (crucial pour l'ESS et les associations RNA).
    """
    url = "https://recherche-entreprises.api.gouv.fr/search"
    params: Dict[str, Any] = {
        "per_page": min(limite, 25),
        "etat_administratif": "A"  # Uniquement les structures actives
    }
    if mots_cles.strip():
        params["q"] = mots_cles.strip()
    if departement.strip():
        params["departement"] = departement.strip()
    if code_postal.strip():
        params["code_postal"] = code_postal.strip()
    if activite_principale.strip():
        params["activite_principale"] = activite_principale.strip()
    if uniquement_ess:
        params["est_ess"] = "true"
    if inclure_associations:
        params["est_association"] = "true"

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return [_formater_entite_api(r) for r in results]
    except Exception:
        return []


def _formater_entite_api(r: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise la réponse JSON de l'API Recherche d'Entreprises."""
    siege = r.get("siege", {}) or {}
    complements = r.get("complements", {}) or {}
    finances = r.get("finances", {}) or {}

    # Extraction du dernier exercice financier publié s'il existe
    dernier_ex = None
    ca_dernier = None
    res_net_dernier = None
    ca_prec = None
    tcac_hist = None

    if isinstance(finances, dict) and len(finances) > 0:
        annees_triees = sorted(finances.keys(), reverse=True)
        dernier_ex = annees_triees[0]
        ca_dernier = finances[dernier_ex].get("ca")
        res_net_dernier = finances[dernier_ex].get("resultat_net")
        if len(annees_triees) >= 2:
            ex_ancien = annees_triees[-1]
            ca_prec = finances[ex_ancien].get("ca")
            nb_ans = max(1, int(dernier_ex[:4]) - int(ex_ancien[:4]))
            if ca_dernier and ca_prec and ca_prec > 0 and ca_dernier > 0:
                tcac_hist = round(((ca_dernier / ca_prec) ** (1.0 / nb_ans) - 1.0) * 100, 1)

    tranche_code = r.get("tranche_effectif_salarie") or siege.get("tranche_effectif_salarie") or "NN"
    etp_estime = TRANCHES_EFFECTIFS_INSEE.get(str(tranche_code), 0.0)
    ca_par_etp = round((ca_dernier / etp_estime), 0) if (ca_dernier and etp_estime >= 1.0) else None

    return {
        "siren": r.get("siren", ""),
        "nom": r.get("nom_complet", "Inconnu"),
        "naf": r.get("activite_principale", ""),
        "date_creation": r.get("date_creation", ""),
        "commune": siege.get("libelle_commune", ""),
        "code_postal": siege.get("code_postal", ""),
        "departement": siege.get("departement", ""),
        "tranche_effectif": tranche_code,
        "etp_estime": etp_estime,
        "est_ess": bool(complements.get("est_ess", False)),
        "est_association": bool(complements.get("est_association", False)),
        "est_siae": bool(complements.get("est_siae", False)),
        "est_societe_mission": bool(complements.get("est_societe_mission", False)),
        "est_rge": bool(complements.get("est_rge", False)),
        "est_qualiopi": bool(complements.get("est_qualiopi", False)),
        "id_rna": complements.get("identifiant_association", "") or "",
        "dernier_exercice": dernier_ex or "Non publié",
        "ca_publie": ca_dernier,
        "resultat_net_publie": res_net_dernier,
        "tcac_historique_pct": tcac_hist,
        "ca_par_etp_estime": ca_par_etp,
    }


def verifier_alertes_bodacc(siren: str) -> List[Dict[str, str]]:
    """
    Interroge gratuitement l'API Open Data BODACC pour détecter d'éventuelles
    procédures collectives (sauvegarde, redressement, liquidation) ou radiations.
    """
    siren_clean = "".join(ch for ch in siren if ch.isdigit())
    if len(siren_clean) != 9:
        return []
    url = "https://bodacc-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/annonces-commerciales/records"
    params = {
        "where": f'registre like "{siren_clean}"',
        "order_by": "dateparution desc",
        "limit": 10
    }
    try:
        resp = requests.get(url, params=params, timeout=8)
        resp.raise_for_status()
        records = resp.json().get("results", [])
        alertes = []
        for rec in records:
            famille = rec.get("familleavis_lib", "") or rec.get("familleavis", "")
            alertes.append({
                "date": rec.get("dateparution", ""),
                "famille": famille,
                "nature": rec.get("typeavis_lib", "") or rec.get("jugement", ""),
                "tribunal": rec.get("tribunal", ""),
                "critique": "Oui" if "procédure" in famille.lower() or "collective" in famille.lower() else "Info"
            })
        return alertes
    except Exception:
        return []


def obtenir_demographie_bassin(code_postal_ou_dep: str) -> Dict[str, Any]:
    """
    Interroge l'API Géo de l'État (geo.api.gouv.fr) pour récupérer la population
    municipale/départementale exacte du bassin d'implantation (sans clé API).
    """
    code = code_postal_ou_dep.strip()
    try:
        if len(code) == 5 and code.isdigit():
            resp = requests.get(
                f"https://geo.api.gouv.fr/communes?codePostal={urllib.parse.quote(code)}&fields=nom,population,codeEpci,departement",
                timeout=6
            )
            resp.raise_for_status()
            communes = resp.json()
            if not communes:
                return {}
            pop_communes = sum(c.get("population", 0) for c in communes)
            epci_code = communes[0].get("codeEpci")
            pop_epci = pop_communes
            nom_epci = "Non rattaché"
            if epci_code:
                r_epci = requests.get(f"https://geo.api.gouv.fr/epcis/{epci_code}?fields=nom,population", timeout=6)
                if r_epci.ok:
                    d_epci = r_epci.json()
                    pop_epci = d_epci.get("population", pop_communes)
                    nom_epci = d_epci.get("nom", "")
            return {
                "commune_principale": communes[0].get("nom", ""),
                "population_code_postal": pop_communes,
                "epci": nom_epci,
                "population_epci": pop_epci,
                "departement": (communes[0].get("departement") or {}).get("nom", "")
            }
    except Exception:
        return {}
    return {}


def generer_classeur_excel_comite(
    titre_rapport: str,
    metadonnees: Dict[str, Any],
    df_synthese: pd.DataFrame,
    df_preuves: pd.DataFrame,
    df_ecosysteme: pd.DataFrame,
    recommandations: List[str]
) -> bytes:
    """
    Génère en mémoire un fichier Excel (.xlsx) professionnel multi-onglets prêt pour le Comité CDC.
    """
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "1_Synthese_Comite_CDC"

    fill_navy = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
    fill_slate = PatternFill(start_color="33547A", end_color="33547A", fill_type="solid")
    fill_zebra = PatternFill(start_color="F4F6F9", end_color="F4F6F9", fill_type="solid")
    font_title = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    font_hdr = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=10, bold=True, color="1E293B")
    font_reg = Font(name="Calibri", size=10, color="1E293B")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Bandeau titre
    ws1.merge_cells("A1:F1")
    ws1["A1"] = titre_rapport
    ws1["A1"].font = font_title
    ws1["A1"].fill = fill_navy
    ws1.row_dimensions[1].height = 28

    row = 3
    for k, v in metadonnees.items():
        ws1.cell(row=row, column=1, value=k).font = font_bold
        ws1.cell(row=row, column=2, value=str(v)).font = font_reg
        ws1.cell(row=row, column=1).fill = fill_zebra
        ws1.cell(row=row, column=1).border = border
        ws1.cell(row=row, column=2).border = border
        row += 1

    row += 1
    ws1.cell(row=row, column=1, value="SYNTHÈSE DES PILIERS & CROISEMENT RÉALITÉ").font = font_hdr
    ws1.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max(2, len(df_synthese.columns)))
    for c in range(1, max(2, len(df_synthese.columns)) + 1):
        ws1.cell(row=row, column=c).fill = fill_slate
    row += 1

    if not df_synthese.empty:
        for c_idx, col_name in enumerate(df_synthese.columns, 1):
            cell = ws1.cell(row=row, column=c_idx, value=col_name)
            cell.font = font_hdr
            cell.fill = fill_navy
            cell.border = border
        row += 1
        for _, r_val in df_synthese.iterrows():
            for c_idx, val in enumerate(r_val, 1):
                cell = ws1.cell(row=row, column=c_idx, value=val)
                cell.font = font_reg
                cell.border = border
                if row % 2 == 0:
                    cell.fill = fill_zebra
            row += 1

    row += 1
    ws1.cell(row=row, column=1, value="RECOMMANDATIONS & CONDITIONS SUSPENSIVES COMITÉ").font = font_hdr
    ws1.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    for c in range(1, 7):
        ws1.cell(row=row, column=c).fill = fill_slate
    row += 1
    for rec in recommandations:
        ws1.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        c = ws1.cell(row=row, column=1, value=f"• {rec}")
        c.font = font_reg
        c.border = border
        row += 1

    for col_i in range(1, 7):
        ws1.column_dimensions[get_column_letter(col_i)].width = 26

    # Onglet 2 : Preuves & Datation
    ws2 = wb.create_sheet(title="2_Preuves_et_Datation")
    _ecrire_df_vers_sheet(ws2, "REGISTRE DES PREUVES & DÉPRÉCIATION TEMPORELLE", df_preuves, fill_navy, fill_zebra, font_title, font_hdr, font_reg, border)

    # Onglet 3 : Concurrents / Écosystème
    ws3 = wb.create_sheet(title="3_Terrain_Concurrents_ESS")
    _ecrire_df_vers_sheet(ws3, "EXTRACTION OPEN DATA : CONCURRENTS & ÉCOSYSTÈME LOCAL", df_ecosysteme, fill_navy, fill_zebra, font_title, font_hdr, font_reg, border)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _ecrire_df_vers_sheet(ws, titre, df, fill_navy, fill_zebra, font_title, font_hdr, font_reg, border):
    ncols = max(4, len(df.columns) if not df.empty else 4)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    ws["A1"] = titre
    ws["A1"].font = font_title
    ws["A1"].fill = fill_navy
    ws.row_dimensions[1].height = 26

    if df.empty:
        ws["A3"] = "Aucune donnée enregistrée."
        return

    for c_idx, col_name in enumerate(df.columns, 1):
        c = ws.cell(row=3, column=c_idx, value=col_name)
        c.font = font_hdr
        c.fill = fill_navy
        c.border = border
        ws.column_dimensions[get_column_letter(c_idx)].width = 22

    for r_idx, (_, r_val) in enumerate(df.iterrows(), start=4):
        for c_idx, val in enumerate(r_val, 1):
            c = ws.cell(row=r_idx, column=c_idx, value=val)
            c.font = font_reg
            c.border = border
            c.alignment = Alignment(wrap_text=True, vertical="center")
            if r_idx % 2 == 0:
                c.fill = fill_zebra
