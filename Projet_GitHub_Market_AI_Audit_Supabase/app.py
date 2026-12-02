def construire_donnees_radar(dossier: Dict[str, Any], score_ajuste: float) -> Dict[str, Any]:
    """Prépare les 3 courbes de la toile d'araignée : A priori (déclaratif), Seuil 65 % et Note pondérée."""
    pieces = normaliser_pieces_dossier(dossier)
    nb_cochees = sum(1 for v in pieces.values() if v["cochee"])

    # 1. Note a priori (lecture déclarative issue de l'entretien et des notes initiales)
    base_declaratif = round(
        (
            float(dossier.get("note_demande", 72.0))
            + float(dossier.get("note_concurrence", 70.0))
            + float(dossier.get("note_barrieres", 70.0))
            + float(dossier.get("note_trajectoire", 70.0))
        ) / 4.0,
        1,
    )
    a_priori_ca = round(min(100.0, max(0.0, 100.0 - max(0.0, float(dossier.get("decote_ca_pct", 10.0)) * 0.6))), 1)
    a_priori_ia = round(min(100.0, max(0.0, 100.0 - max(0.0, float(dossier.get("stress_ia_pct", 10.0)) * 0.6))), 1)
    a_priori_preuves = 85.0 if nb_cochees >= 2 else 65.0
    a_priori_red_flags = 90.0 if int(dossier.get("nb_alertes_bloquantes", 0)) == 0 else 60.0
    a_priori_global = round(min(100.0, max(float(dossier.get("score_brut", 72.0)), base_declaratif)), 1)

    # 2. Note pondérée (preuves datées + marché/NAF + regard de l'auditeur)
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
