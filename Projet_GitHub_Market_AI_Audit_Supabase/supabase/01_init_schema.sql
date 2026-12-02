-- ============================================================================
-- SCHEMA SUPABASE : PLATEFORME INDÉPENDANTE D'AUDIT MARCHÉ, ÉCOSYSTÈME & IA
-- Compatible multi-missions (CDC, Fonds privés, Banques, M&A, Collectivités, DLA...)
-- À coller et exécuter dans le "SQL Editor" de votre projet Supabase
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Table principale des missions d'audit
CREATE TABLE IF NOT EXISTS public.market_audits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    nom_cible TEXT NOT NULL,
    siren_ou_rna TEXT DEFAULT '',
    code_postal TEXT DEFAULT '',
    code_naf TEXT DEFAULT '',
    typologie_cible TEXT NOT NULL CHECK (typologie_cible IN ('PME', 'ESS')),
    referentiel_mission TEXT NOT NULL DEFAULT 'Investisseur Institutionnel / CDC',
    montant_operation_ke NUMERIC DEFAULT 0,
    horizon_ans INTEGER DEFAULT 5,
    statut_mission TEXT DEFAULT 'En cours',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Table des évaluations, paramètres métiers (JSONB) et passerelles Finance/RH
CREATE TABLE IF NOT EXISTS public.market_assessments (
    audit_id UUID PRIMARY KEY REFERENCES public.market_audits(id) ON DELETE CASCADE,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    score_brut NUMERIC DEFAULT 0,
    score_ajuste NUMERIC DEFAULT 0,
    nb_red_flags INTEGER DEFAULT 0,
    avis_recommande TEXT DEFAULT '',
    haircut_ca_pct TEXT DEFAULT '0%',
    stress_prix_ia_pct NUMERIC DEFAULT 0,
    surcout_echelle_ess_ke NUMERIC DEFAULT 0,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Registre des preuves, conventions ESS & datation (avec lien Supabase Storage optionnel)
CREATE TABLE IF NOT EXISTS public.market_evidences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_id UUID NOT NULL REFERENCES public.market_audits(id) ON DELETE CASCADE,
    pilier_ou_nature TEXT NOT NULL,
    intitule_piece TEXT NOT NULL,
    montant_annuel_ke NUMERIC DEFAULT 0,
    date_reference DATE NOT NULL DEFAULT CURRENT_DATE,
    type_source TEXT NOT NULL,
    indice_probant NUMERIC DEFAULT 0.5,
    constat TEXT DEFAULT '',
    storage_path TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 4. Grille d'entretien contradictoire dirigeant
CREATE TABLE IF NOT EXISTS public.market_interviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_id UUID NOT NULL REFERENCES public.market_audits(id) ON DELETE CASCADE,
    code_question TEXT NOT NULL,
    conviction TEXT DEFAULT 'À approfondir',
    notes_auditeur TEXT DEFAULT '',
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(audit_id, code_question)
);

-- Index de performance
CREATE INDEX IF NOT EXISTS idx_market_audits_type ON public.market_audits(typologie_cible);
CREATE INDEX IF NOT EXISTS idx_market_evidences_audit ON public.market_evidences(audit_id);
CREATE INDEX IF NOT EXISTS idx_market_interviews_audit ON public.market_interviews(audit_id);

-- Activation RLS (Row Level Security)
ALTER TABLE public.market_audits ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_evidences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_interviews ENABLE ROW LEVEL SECURITY;

-- Politiques RLS : accès complet aux utilisateurs authentifiés du cabinet
-- (ou clé service_role / anon selon la configuration de votre cabinet)
DROP POLICY IF EXISTS "Acces cabinet audits" ON public.market_audits;
CREATE POLICY "Acces cabinet audits" ON public.market_audits
    FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Acces cabinet assessments" ON public.market_assessments;
CREATE POLICY "Acces cabinet assessments" ON public.market_assessments
    FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Acces cabinet evidences" ON public.market_evidences;
CREATE POLICY "Acces cabinet evidences" ON public.market_evidences
    FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Acces cabinet interviews" ON public.market_interviews;
CREATE POLICY "Acces cabinet interviews" ON public.market_interviews
    FOR ALL USING (true) WITH CHECK (true);

-- Création optionnelle du bucket privé Data Room dans Supabase Storage
INSERT INTO storage.buckets (id, name, public)
VALUES ('dataroom-marche', 'dataroom-marche', false)
ON CONFLICT (id) DO NOTHING;
