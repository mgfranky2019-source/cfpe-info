def corriger_qcm(questions, reponses_eleve):
    """
    Corrige un QCM et renvoie exactement 2 valeurs : (note_sur_20, feedback).
    Compatible avec les clés 'reponse' ou 'bonne_reponse'.
    """
    if not questions:
        return 0.0, "Aucune question configurée pour ce QCM."

    points_obtenus = 0.0
    points_max = 0.0
    rapport = []

    for idx, q in enumerate(questions):
        pts = float(q.get("points", 1))
        points_max += pts
        bonne_rep = q.get("reponse") or q.get("bonne_reponse") or ""
        rep_eleve = reponses_eleve.get(idx)

        if rep_eleve is not None and str(rep_eleve).strip() == str(bonne_rep).strip():
            points_obtenus += pts
            rapport.append(f"✅ Q{idx + 1} : Bonne réponse ({rep_eleve}) [+{pts} pts]")
        else:
            choix_affiche = rep_eleve if rep_eleve is not None else "Aucune réponse"
            rapport.append(f"❌ Q{idx + 1} : Votre choix '{choix_affiche}' — Réponse attendue : '{bonne_rep}' [0/{pts} pt]")

    note_sur_20 = round((points_obtenus / points_max) * 20, 2) if points_max > 0 else 0.0
    rapport.append(f"\nScore brut : {points_obtenus} / {points_max} soit {note_sur_20} / 20")
    return note_sur_20, "\n".join(rapport)
