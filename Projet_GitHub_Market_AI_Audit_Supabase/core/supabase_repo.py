# -*- coding: utf-8 -*-
"""
Couche d'accès aux données Supabase (PostgreSQL + Storage + Auth optionnelle).
Dispose d'un mode de repli automatique en mémoire (st.session_state) si les clés
SUPABASE_URL / SUPABASE_KEY ne sont pas encore configurées, pour tester immédiatement.
"""

import os
import uuid
from datetime import date, datetime
from typing import Dict, List, Any, Optional
import streamlit as st

try:
    from supabase import create_client, Client
    HAS_SUPABASE_LIB = True
except ImportError:
    HAS_SUPABASE_LIB = False
    Client = Any


@st.cache_resource(show_spinner=False)
def get_supabase_client() -> Optional[Client]:
    """Initialise le client Supabase depuis st.secrets ou les variables d'environnement."""
    if not HAS_SUPABASE_LIB:
        return None
    url = None
    key = None
    try:
        if "SUPABASE_URL" in st.secrets and "SUPABASE_KEY" in st.secrets:
            url = st.secrets["SUPABASE_URL"]
            key = st.secrets["SUPABASE_KEY"]
        elif "supabase" in st.secrets:
            url = st.secrets["supabase"].get("url")
            key = st.secrets["supabase"].get("key")
    except Exception:
        pass

    url = url or os.environ.get("SUPABASE_URL")
    key = key or os.environ.get("SUPABASE_KEY")

    if url and key and "votre-id-projet" not in url:
        try:
            return create_client(url, key)
        except Exception:
            return None
    return None


def _init_local_store():
    if "_local_db" not in st.session_state:
        st.session_state._local_db = {
            "audits": [
                {
                    "id": "demo-pme-001",
                    "nom_cible": "Exemple PME Industrie & Services SAS",
                    "siren_ou_rna": "",
                    "code_postal": "35000",
                    "code_naf": "62.02A",
                    "typologie_cible": "PME",
                    "referentiel_mission": "Investisseur Institutionnel / Impact Territorial (ex: CDC)",
                    "montant_operation_ke": 1500.0,
                    "horizon_ans": 7,
                    "statut_mission": "En cours",
                    "updated_at": datetime.now().isoformat(),
                },
                {
                    "id": "demo-ess-002",
                    "nom_cible": "Exemple SCIC / Association Territoire Solidaire",
                    "siren_ou_rna": "",
                    "code_postal": "35410",
                    "code_naf": "88.99B",
                    "typologie_cible": "ESS",
                    "referentiel_mission": "Quasi-Fonds Propres & Impact (CDC / Banque des Territoires / Fonds Impact)",
                    "montant_operation_ke": 150.0,
                    "horizon_ans": 7,
                    "statut_mission": "En cours",
                    "updated_at": datetime.now().isoformat(),
                },
            ],
            "assessments": {},
            "evidences": {},
            "interviews": {},
        }


def est_connecte_supabase() -> bool:
    return get_supabase_client() is not None


def lister_missions() -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    if sb:
        try:
            res = sb.table("market_audits").select("*").order("updated_at", desc=True).execute()
            return res.data or []
        except Exception as e:
            st.warning(f"Lecture Supabase impossible ({e}). Bascule sur mémoire locale.")
    _init_local_store()
    return st.session_state._local_db["audits"]


def creer_mission(data: Dict[str, Any]) -> Dict[str, Any]:
    sb = get_supabase_client()
    payload = {
        "nom_cible": data["nom_cible"],
        "siren_ou_rna": data.get("siren_ou_rna", ""),
        "code_postal": data.get("code_postal", ""),
        "code_naf": data.get("code_naf", ""),
        "typologie_cible": data["typologie_cible"],
        "referentiel_mission": data["referentiel_mission"],
        "montant_operation_ke": float(data.get("montant_operation_ke", 0)),
        "horizon_ans": int(data.get("horizon_ans", 5)),
        "statut_mission": data.get("statut_mission", "En cours"),
    }
    if sb:
        res = sb.table("market_audits").insert(payload).execute()
        if res.data:
            return res.data[0]
    _init_local_store()
    payload["id"] = str(uuid.uuid4())
    payload["updated_at"] = datetime.now().isoformat()
    st.session_state._local_db["audits"].insert(0, payload)
    return payload


def maj_metadonnees_mission(audit_id: str, updates: Dict[str, Any]) -> None:
    updates["updated_at"] = datetime.now().isoformat()
    sb = get_supabase_client()
    if sb:
        sb.table("market_audits").update(updates).eq("id", audit_id).execute()
        return
    _init_local_store()
    for a in st.session_state._local_db["audits"]:
        if a["id"] == audit_id:
            a.update(updates)
            break


def supprimer_mission(audit_id: str) -> None:
    sb = get_supabase_client()
    if sb:
        sb.table("market_audits").delete().eq("id", audit_id).execute()
        return
    _init_local_store()
    st.session_state._local_db["audits"] = [a for a in st.session_state._local_db["audits"] if a["id"] != audit_id]


def charger_assessment(audit_id: str) -> Dict[str, Any]:
    sb = get_supabase_client()
    if sb:
        try:
            res = sb.table("market_assessments").select("*").eq("audit_id", audit_id).execute()
            if res.data:
                return res.data[0]
        except Exception:
            pass
    _init_local_store()
    return st.session_state._local_db["assessments"].get(audit_id, {})


def sauvegarder_assessment(audit_id: str, record: Dict[str, Any]) -> bool:
    record["audit_id"] = audit_id
    record["updated_at"] = datetime.now().isoformat()
    sb = get_supabase_client()
    if sb:
        try:
            sb.table("market_assessments").upsert(record, on_conflict="audit_id").execute()
            sb.table("market_audits").update({"updated_at": record["updated_at"]}).eq("id", audit_id).execute()
            return True
        except Exception as e:
            st.error(f"Erreur sauvegarde Supabase : {e}")
            return False
    _init_local_store()
    st.session_state._local_db["assessments"][audit_id] = record
    return True


def lister_preuves(audit_id: str) -> List[Dict[str, Any]]:
    sb = get_supabase_client()
    if sb:
        try:
            res = sb.table("market_evidences").select("*").eq("audit_id", audit_id).order("created_at", desc=False).execute()
            return res.data or []
        except Exception:
            pass
    _init_local_store()
    return st.session_state._local_db["evidences"].get(audit_id, [])


def ajouter_preuve(audit_id: str, piece: Dict[str, Any], file_bytes: Optional[bytes] = None, filename: str = "") -> bool:
    storage_path = ""
    sb = get_supabase_client()
    if sb and file_bytes and filename:
        try:
            safe_name = f"{audit_id}/{uuid.uuid4().hex[:8]}_{filename}"
            sb.storage.from_("dataroom-marche").upload(safe_name, file_bytes)
            storage_path = safe_name
        except Exception as e:
            st.warning(f"Upload fichier Storage ignoré ({e}) — métadonnées enregistrées.")

    row = {
        "audit_id": audit_id,
        "pilier_ou_nature": piece["pilier_ou_nature"],
        "intitule_piece": piece["intitule_piece"],
        "montant_annuel_ke": float(piece.get("montant_annuel_ke", 0.0)),
        "date_reference": piece["date_reference"].isoformat() if isinstance(piece["date_reference"], date) else str(piece["date_reference"]),
        "type_source": piece["type_source"],
        "indice_probant": float(piece.get("indice_probant", 0.5)),
        "constat": piece.get("constat", ""),
        "storage_path": storage_path,
    }
    if sb:
        try:
            sb.table("market_evidences").insert(row).execute()
            return True
        except Exception as e:
            st.error(f"Erreur ajout preuve : {e}")
            return False
    _init_local_store()
    row["id"] = str(uuid.uuid4())
    st.session_state._local_db["evidences"].setdefault(audit_id, []).append(row)
    return True


def supprimer_preuve(audit_id: str, evidence_id: str) -> None:
    sb = get_supabase_client()
    if sb:
        sb.table("market_evidences").delete().eq("id", evidence_id).execute()
        return
    _init_local_store()
    evs = st.session_state._local_db["evidences"].get(audit_id, [])
    st.session_state._local_db["evidences"][audit_id] = [e for e in evs if e.get("id") != evidence_id]


def charger_entretien(audit_id: str) -> Dict[str, Dict[str, str]]:
    sb = get_supabase_client()
    if sb:
        try:
            res = sb.table("market_interviews").select("*").eq("audit_id", audit_id).execute()
            return {r["code_question"]: {"conviction": r["conviction"], "notes_auditeur": r["notes_auditeur"]} for r in (res.data or [])}
        except Exception:
            pass
    _init_local_store()
    return st.session_state._local_db["interviews"].get(audit_id, {})


def sauvegarder_entretien(audit_id: str, reponses: Dict[str, Dict[str, str]]) -> bool:
    sb = get_supabase_client()
    now_iso = datetime.now().isoformat()
    if sb:
        try:
            rows = [
                {
                    "audit_id": audit_id,
                    "code_question": code,
                    "conviction": val["conviction"],
                    "notes_auditeur": val["notes_auditeur"],
                    "updated_at": now_iso,
                }
                for code, val in reponses.items()
            ]
            sb.table("market_interviews").upsert(rows, on_conflict="audit_id,code_question").execute()
            return True
        except Exception as e:
            st.error(f"Erreur sauvegarde entretien : {e}")
            return False
    _init_local_store()
    st.session_state._local_db["interviews"][audit_id] = reponses
    return True
