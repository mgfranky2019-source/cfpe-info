import openpyxl
from io import BytesIO

def corriger_fichier_excel(fichier_bytes, titre_devoir=""):
    """
    Corrige automatiquement les 5 exercices Excel (formules, références $, fonctions, listes déroulantes).
    """
    try:
        flux1 = BytesIO(fichier_bytes)
        flux2 = BytesIO(fichier_bytes)
        wb_formules = openpyxl.load_workbook(flux1, data_only=False)
        wb_valeurs = openpyxl.load_workbook(flux2, data_only=True)
        
        ws_f = wb_formules.active
        ws_v = wb_valeurs.active
        
        score = 0.0
        rapport = []
        titre_min = titre_devoir.lower()

        def verifier_cellule(cellule, mots_cles_formule, valeur_attendue, points, label, tolerance=5):
            nonlocal score
            formule = str(ws_f[cellule].value or "").upper().replace(" ", "")
            valeur = ws_v[cellule].value
            
            ok_formule = formule.startswith("=") and all(mc.upper() in formule for mc in mots_cles_formule)
            ok_valeur = False
            if isinstance(valeur, (int, float)) and valeur_attendue is not None:
                ok_valeur = abs(valeur - valeur_attendue) <= tolerance
            elif valeur_attendue is None:
                ok_valeur = True

            if ok_formule and ok_valeur:
                score += points
                rapport.append(f"✅ {label} ({cellule}) : Parfait ({formule})")
            elif ok_formule and not ok_valeur:
                score += points / 2
                rapport.append(f"⚠️ {label} ({cellule}) : Formule OK mais résultat inexact ({valeur})")
            else:
                rapport.append(f"❌ {label} ({cellule}) : Attendu {mots_cles_formule}, trouvé '{formule}'")

        # EXERCICE 1 : Boutique Pointe-Noire (TVA & $)
        if "exercice 1" in titre_min or "boutique" in titre_min or "tva" in titre_min:
            verifier_cellule("D4", ["B4*C4"], 97500, 3, "Total HT ligne 4")
            verifier_cellule("E4", ["D4", "$B$1"], 17550, 4, "Montant TVA avec $B$1")
            verifier_cellule("E8", ["D8", "$B$1"], 24300, 3, "Recopie TVA avec $B$1")
            verifier_cellule("F4", ["D4+E4"], 115050, 3, "Total TTC ligne 4")
            verifier_cellule("F9", ["SOMME(F4:F8)"], 484390, 4, "Somme Total TTC")
            verifier_cellule("B11", ["MOYENNE(F4:F8)"], 96878, 3, "Moyenne TTC")

        # EXERCICE 2 : Paie Brazzaville (Primes & Cotisations $)
        elif "exercice 2" in titre_min or "paie" in titre_min or "salaire" in titre_min:
            verifier_cellule("D4", ["C4", "$B$1"], 12500, 4, "Prime ancienneté avec $B$1")
            verifier_cellule("E4", ["C4+D4"], 262500, 3, "Salaire Brut")
            verifier_cellule("F4", ["E4", "$E$1"], 9188, 4, "Cotisation avec $E$1")
            verifier_cellule("G4", ["E4-F4"], 253313, 3, "Salaire Net")
            verifier_cellule("G9", ["SOMME(G4:G8)"], 1529998, 3, "Somme Salaire Net")
            verifier_cellule("B11", ["MOYENNE(G4:G8)"], 306000, 3, "Salaire Net Moyen")

        # EXERCICE 3 : Grille de remises (Références mixtes $B5 / C$4)
        elif "exercice 3" in titre_min or "remise" in titre_min or "mixte" in titre_min:
            verifier_cellule("C5", ["$B5", "C$4"], 26600, 5, "Formule mixte C5 ($B5 et C$4)")
            verifier_cellule("G5", ["$B5", "G$4"], 21000, 4, "Recopie droite G5")
            verifier_cellule("C9", ["$B9", "C$4"], 17575, 4, "Recopie bas C9")
            verifier_cellule("G9", ["$B9", "G$4"], 13875, 4, "Recopie diagonale G9")
            verifier_cellule("G10", ["MOYENNE(G5:G9)"], 17625, 3, "Moyenne palier 25%")

        # EXERCICE 4 : Quincaillerie (Mixtes + Absolues + Marge)
        elif "exercice 4" in titre_min or "quincaillerie" in titre_min or "marge" in titre_min:
            verifier_cellule("C5", ["$B5", "$E$1", "C$4", "$B$1"], 49531, 6, "Formule complexe C5")
            verifier_cellule("F9", ["$B9", "$E$1", "F$4", "$B$1"], 86671, 5, "Recopie complète F9")
            verifier_cellule("G5", ["B5", "$E$1", "$E$4"], 9125, 5, "Marge nette 25% G5")
            verifier_cellule("B12", ["MAX(F5:F9)"], 86671, 4, "Prix TTC Max")

        # EXERCICE 5 : Agence de voyages (Listes déroulantes & RECHERCHEV)
        elif "exercice 5" in titre_min or "voyage" in titre_min or "validation" in titre_min:
            validations = ws_f.data_validations.dataValidation
            a_liste_dest = any(dv.type == "list" and "F2" in str(dv.sqref) for dv in validations)
            a_liste_classe = any(dv.type == "list" and "G2" in str(dv.sqref) for dv in validations)
            
            if a_liste_dest:
                score += 4
                rapport.append("✅ Liste déroulante Destinations (F2:F5) : Configurée")
            else:
                rapport.append("❌ Liste déroulante Destinations (F2:F5) : Manquante")

            if a_liste_classe:
                score += 4
                rapport.append("✅ Liste déroulante Classes (G2:G5) : Configurée")
            else:
                rapport.append("❌ Liste déroulante Classes (G2:G5) : Manquante")

            verifier_cellule("I2", ["RECHERCHEV", "$A$2:$C$6"], None, 6, "Prix Unitaire TTC (RECHERCHEV)")
            verifier_cellule("J2", ["H2*I2"], None, 3, "Total Réservation J2")
            verifier_cellule("J6", ["SOMME(J2:J5)"], None, 3, "Total Général J6")

        # PAR DÉFAUT
        else:
            verifier_cellule("D4", ["B4*C4"], 97500, 5, "Total HT")
            verifier_cellule("E4", ["$B$1"], 17550, 5, "TVA avec référence absolue $")
            verifier_cellule("F4", ["D4+E4"], 115050, 5, "Total TTC")
            verifier_cellule("F9", ["SOMME"], 484390, 5, "Somme générale")

        return round(min(score, 20.0), 2), "\n".join(rapport)

    except Exception as e:
        return 0.0, f"❌ Erreur lors de la lecture du fichier Excel : {str(e)}"
