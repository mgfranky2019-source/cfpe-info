def corriger_td_pas_a_pas(etapes_config, reponses_eleve):
    """
    Corrige un TD pas à pas où chaque étape attend un résultat précis (nombre ou texte).
    etapes_config : liste de dicts [{"titre": "...", "consigne": "...", "reponse_attendue": ..., "type": "nombre"|"texte", "points": 5}]
    reponses_eleve : dict {index_etape: valeur_saisie}
    """
    score = 0.0
    rapport = []

    for idx, etape in enumerate(etapes_config):
        attendu = etape["reponse_attendue"]
        points = float(etape.get("points", 5))
        type_rep = etape.get("type", "nombre")
        saisie = reponses_eleve.get(idx, "")

        if type_rep == "nombre":
            try:
                # Nettoyage des espaces ou symboles (ex: "97 500" -> 97500)
                val_eleve = float(str(saisie).replace(" ", "").replace(",", ".").replace("FCFA", "").strip())
                val_attendue = float(str(attendu).replace(" ", "").replace(",", ".").strip())
                if abs(val_eleve - val_attendue) <= 2.0:  # Tolérance d'arrondi de 2 unités
                    score += points
                    rapport.append(f"✅ Étape {idx+1} ({etape['titre']}) : Correct ({val_eleve})")
                else:
                    rapport.append(f"❌ Étape {idx+1} ({etape['titre']}) : Saisi '{saisie}', attendu '{attendu}'")
            except ValueError:
                rapport.append(f"❌ Étape {idx+1} ({etape['titre']}) : Valeur numérique invalide ('{saisie}')")
        else:
            # Comparaison texte/formule insensible à la casse et aux espaces
            txt_eleve = str(saisie).strip().upper().replace(" ", "")
            txt_attendu = str(attendu).strip().upper().replace(" ", "")
            if txt_eleve == txt_attendu and txt_eleve != "":
                score += points
                rapport.append(f"✅ Étape {idx+1} ({etape['titre']}) : Correct ({saisie})")
            else:
                rapport.append(f"❌ Étape {idx+1} ({etape['titre']}) : Saisi '{saisie}', attendu '{attendu}'")

    return round(min(score, 20.0), 2), "\n".join(rapport)
