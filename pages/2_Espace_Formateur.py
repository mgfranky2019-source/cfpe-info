import streamlit as st
import pandas as pd
import json
from io import BytesIO
from datetime import datetime, time, timezone
from modules.database import (
    creer_devoir,
    lister_devoirs,
    basculer_statut_devoir,
    recuperer_toutes_soumissions,
    importer_apprenants_lot,
    lister_tous_les_apprenants,
    mettre_a_jour_profil,
    supprimer_apprenant
)

st.set_page_config(page_title="Espace Formateur", page_icon="👨‍🏫", layout="wide")

user = st.session_state.get("user") or st.session_state.get("utilisateur")
if not user:
    st.warning("Veuillez vous connecter depuis la page d'accueil.")
    st.stop()

if str(user.get("role", "")).lower() not in ["prof", "formateur"]:
    st.error("Accès réservé aux formateurs.")
    st.stop()

nom_affiche = user.get("nom_complet") or user.get("nom") or "Formateur"
st.title(f"👨‍🏫 Tableau de bord Formateur — {nom_affiche}")

tab_notes, tab_creer, tab_eleves = st.tabs([
    "📊 Relevé des notes & Clôture",
    "➕ Publier un devoir / TD chronométré",
    "👥 Gestion des Apprenants (Import Excel)"
])

with tab_notes:
    st.subheader("Contrôle des évaluations en cours")
    devoirs = lister_devoirs(uniquement_actifs=False)
    for d in devoirs:
        col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
        col1.write(f"**{d['titre']}** ({d['type_devoir']})")
        col2.write(f"⏱️ Durée : {d['duree_minutes']} min")
        statut_txt = "🟢 Ouvert" if d["actif"] else "🔴 Fermé"
        col3.write(statut_txt)
        btn_label = "Fermer maintenant" if d["actif"] else "Rouvrir"
        if col4.button(btn_label, key=f"toggle_{d['id']}"):
            basculer_statut_devoir(d["id"], not d["actif"])
            st.rerun()

    st.divider()
    st.subheader("Copies et notes enregistrées")
    soumissions = recuperer_toutes_soumissions()
    if not soumissions:
        st.info("Aucune copie enregistrée pour le moment.")
    else:
        tous_apprenants = lister_tous_les_apprenants()
        dict_noms = {
            a["id"]: (a.get("nom_complet") or a.get("nom") or "Sans nom")
            for a in tous_apprenants
        }

        lignes = []
        for s in soumissions:
            if s.get("utilisateurs"):
                eleve_nom = s["utilisateurs"].get("nom_complet") or s["utilisateurs"].get("nom") or "Inconnu"
            else:
                uid = s.get("utilisateur_id") or s.get("user_id") or s.get("apprenant_id")
                eleve_nom = dict_noms.get(uid, f"Inconnu (ID: {uid})")

            devoir_titre = s["devoirs"]["titre"] if s.get("devoirs") else "Devoir supprimé"
            lignes.append({
                "Apprenant": eleve_nom,
                "Devoir": devoir_titre,
                "Note (/20)": s["note"],
                "Mode soumission": s.get("statut_soumission", "MANUEL"),
                "Date": s["date_envoi"][:16].replace("T", " "),
                "Fichier / Détail": s["fichier_url"] or "En ligne (QCM / TD)"
            })
        df = pd.DataFrame(lignes)
        st.dataframe(df, use_container_width=True)

with tab_creer:
    st.subheader("Créer une nouvelle évaluation")
    type_devoir = st.selectbox(
        "Choisissez le type d'évaluation :",
        ["QCM", "EXCEL", "TD_PAS_A_PAS"]
    )

    with st.form("form_nouveau_devoir"):
        titre = st.text_input("Titre du devoir / TD", value="Évaluation N°1 - Informatique de base II")
        description = st.text_area("Consignes générales", value="Répondez attentivement avant la fin du temps imparti.")
        c1, c2, c3 = st.columns(3)
        duree_minutes = c1.number_input("Temps alloué (minutes)", min_value=1, max_value=240, value=60)
        utiliser_limite = c2.checkbox("Fixer une date/heure de fermeture globale")
        date_cloture = c3.date_input("Date de clôture")
        heure_cloture = c3.time_input("Heure de clôture", value=time(18, 0))

        configuration_json = None

        if type_devoir == "QCM":
            questions_defaut = [
                {"question": "1. Sur quoi s’appuie un ordinateur pour exécuter un programme ?", "options": ["Sur un logiciel", "Sur le matériel", "Sur une interaction", "Aucune bonne réponse"], "reponse": "Sur une interaction", "points": 4, "explication": "Interaction constante entre matériel et logiciel."},
                {"question": "2. Comment peut-on définir le hardware ?", "options": ["Un stockage des données", "Une partie physique de l’ordinateur", "Une mémoire", "Aucune bonne réponse"], "reponse": "Une partie physique de l’ordinateur", "points": 4, "explication": "Partie physique de l'ordinateur."},
                {"question": "3. Combien de sous-couches trouve-t-on dans le hardware ?", "options": ["5", "4", "3", "Aucune bonne réponse"], "reponse": "4", "points": 4, "explication": "CPU / RAM / SSD / Périphériques."},
                {"question": "4. Choisir la réponse qui ne fait pas office d’un système d’exploitation :", "options": ["CPU, macOS, Windows", "Androïd, Linux, Windows", "Windows, macOS, Androïd", "Aucune bonne réponse"], "reponse": "CPU, macOS, Windows", "points": 4, "explication": "Le CPU est un processeur matériel."},
                {"question": "5. C’est quoi l’informatique ?", "options": ["La science du traitement des machines", "La science du traitement rationnel et automatique de l’information", "L’ordinateur", "Aucune bonne réponse"], "reponse": "La science du traitement rationnel et automatique de l’information", "points": 4, "explication": "Traitement rationnel et automatique de l’information."},
                {"question": "6. Cocher la bonne réponse dans le cycle d’exécution d’un programme", "options": ["Début, Création de processus, Exécution, Appels système, Terminaison", "Chargement, Création de processus, Exécution, Appels système, Terminaison", "Chargement, Création de processus, Exécution, Appels système, Fin", "Aucune bonne réponse"], "reponse": "Chargement, Création de processus, Exécution, Appels système, Terminaison", "points": 1, "explication": "Chargement, Création de processus, Exécution, Appels système, Terminaison."},
                {"question": "7. C’est quoi l’informatique ?", "options": ["La science du traitement des machines", "La science du traitement rationnel et automatique de l’information", "L’ordinateur", "Aucune bonne réponse"], "reponse": "La science du traitement rationnel et automatique de l’information", "points": 1, "explication": "La science du traitement rationnel et automatique de l’information."},
                {"question": "8. Quel est le synonyme du mot Donnée", "options": ["Traitement", "Informatique", "Algorithme", "Aucune bonne réponse"], "reponse": "Aucune bonne réponse", "points": 1, "explication": "La donnée est une information."},
                {"question": "9. Quels sont les piliers de la définition de l’informatique", "options": ["Information et donnée", "Information et algorithme", "Information et traitement", "Aucune bonne réponse"], "reponse": "Information et algorithme", "points": 1, "explication": "Les deux piliers de la définition de l’informatique sont : information ou donnée et traitement automatique ou algorithme."},
                {"question": "10. Dans le traitement, que représente pour vous cette date : 01/12/2026", "options": ["Une valeur brute d'une mesure", "Une valeur non chiffrée", "Une valeur isolée", "Aucune bonne réponse"], "reponse": "Une valeur isolée", "points": 1, "explication": "C’est une date qui n’est pas mise dans un contexte (interprété)."},
                {"question": "11. Comment peut-on nommer cette phrase : « La température corporelle du patient est de 38.5 °C »", "options": ["Une donnée brute", "Une information interprétée", "Une valeur réelle", "Aucune bonne réponse"], "reponse": "Une information interprétée", "points": 1, "explication": "Nous sommes dans un contexte précis et comprenons que c’est une information qu’on nous transmet."},
                {"question": "12. Comment appelle-t-on l’unité élémentaire d'information", "options": ["Nibble", "Bit", "Byte", "Aucune bonne réponse"], "reponse": "Bit", "points": 1, "explication": "Le Bit ou Binary Digit est l'unité élémentaire d'information."},
                {"question": "13. Que représente ce groupement 1001", "options": ["Bit", "Octet", "Nibble", "Aucune bonne réponse"], "reponse": "Nibble", "points": 1, "explication": "Ces quatre bits représentent un demi-octet ou un nibble."},
                {"question": "14. Convertir le nombre binaire (1011)2 en base décimale", "options": ["7", "12", "10", "Aucune bonne réponse"], "reponse": "Aucune bonne réponse", "points": 1, "explication": "1000 (8) ; 1001 (9) ; 1010 (10) ; 1011 (11)."},
                {"question": "15. Convertir le nombre binaire (10101101)2 en base décimale", "options": ["128", "173", "185", "Aucune bonne réponse"], "reponse": "173", "points": 1, "explication": "(10101101)2 = 128+32+8+4+1 = 173."},
                {"question": "16. Convertir le nombre hexadécimal 0xA8 en base décimale", "options": ["168", "158", "160", "Aucune bonne réponse"], "reponse": "168", "points": 1, "explication": "160 + 8 = 168."},
                {"question": "17. Dans le code hexadécimal : 43 41 50 45, une erreur s’est glissée empêchant de bien écrire CFPE. Choisir la bonne valeur en partant de « C » qui vaut 43 en hexadécimal et correspond à 67 en code ASCII", "options": ["41", "45", "46", "Aucune bonne réponse"], "reponse": "46", "points": 1, "explication": "A(65) ; B(66) ; C(67) ; D(68) ; E(69) ; F(70) / 70 = F -> (46)16."},
                {"question": "18. Convertir le nombre 74 de la base décimale en binaire", "options": ["01001010", "01001110", "01001001", "Aucune bonne réponse"], "reponse": "01001010", "points": 1, "explication": "Voir explication dans le cours, page 3."},
                {"question": "19. Convertir le nombre (01001001)2 en décimale", "options": ["71", "73", "75", "Aucune bonne réponse"], "reponse": "73", "points": 1, "explication": "On retire une unité du précédent exercice : 73."},
                {"question": "20. Quelle est la représentation binaire sur 4 bits du chiffre hexadécimal 5", "options": ["1111", "0011", "0110", "Aucune bonne réponse"], "reponse": "Aucune bonne réponse", "points": 1, "explication": "Chaque chiffre hexadécimal est représenté exactement par 4 bits (0101 = 4+1 = 5)."}
              ]
            json_qcm = st.text_area("Questions (JSON)", value=json.dumps(questions_defaut, indent=2, ensure_ascii=False), height=200)
            try:
                configuration_json = json.loads(json_qcm)
            except Exception as e:
                st.error(f"Erreur JSON : {e}")

        submit_devoir = st.form_submit_button("🚀 Publier l'évaluation")

        if submit_devoir:
            date_limite_iso = None
            if utiliser_limite:
                dt_cloture = datetime.combine(date_cloture, heure_cloture).replace(tzinfo=timezone.utc)
                date_limite_iso = dt_cloture.isoformat()

            creer_devoir(
                titre=titre.strip(),
                description=description.strip(),
                type_devoir=type_devoir,
                duree_minutes=int(duree_minutes),
                date_limite_iso=date_limite_iso,
                bareme_qcm=configuration_json
            )

            st.success("✅ Évaluation publiée avec succès !")
            st.rerun()

with tab_eleves:
    col_ajout, col_excel = st.columns(2)

    with col_ajout:
        st.subheader("➕ Ajouter un apprenant")
        with st.form("form_ajout_eleve"):
            nom_eleve = st.text_input("Nom et Prénom")
            email_eleve = st.text_input("Identifiant / Email")
            mdp_eleve = st.text_input("Mot de passe", value="CFPE2026")
            if st.form_submit_button("Enregistrer l'apprenant"):
                if nom_eleve.strip() and email_eleve.strip() and mdp_eleve.strip():
                    ajoutes, ignores = importer_apprenants_lot([{
                        "nom": nom_eleve.strip(),
                        "email": email_eleve.strip(),
                        "mot_de_passe": mdp_eleve.strip()
                    }])
                    if ajoutes:
                        st.success(f"✅ {nom_eleve} a été créé !")
                        st.rerun()
                    else:
                        st.warning("⚠️ Cet identifiant/email existe déjà.")
                else:
                    st.error("Veuillez remplir tous les champs.")

    with col_excel:
        st.subheader("📥 Importer une classe (Excel .xlsx)")
        st.caption("Colonnes requises : `nom`, `email`, `mot_de_passe`")
        fichier_excel = st.file_uploader("Choisir le fichier Excel", type=["xlsx"])
        if fichier_excel and st.button("Lancer l'importation"):
            df_import = pd.read_excel(fichier_excel)
            ajoutes, ignores = importer_apprenants_lot(df_import.to_dict(orient="records"))
            st.success(f"✅ {ajoutes} apprenant(s) ajouté(s) ({ignores} ignoré(s)).")
            st.rerun()

    st.divider()
    st.subheader("📋 Liste des apprenants inscrits")
    apprenants = lister_tous_les_apprenants()
    if apprenants:
        st.dataframe(pd.DataFrame(apprenants), use_container_width=True)

        st.markdown("**🗑️ Supprimer un apprenant**")
        c_sel, c_btn = st.columns([3, 1])
        options_eleves = {f"{a['nom']} ({a['email']})": a["id"] for a in apprenants}
        choix_suppr = c_sel.selectbox(
            "Sélectionner l'apprenant à retirer",
            list(options_eleves.keys()),
            label_visibility="collapsed"
        )
        if c_btn.button("🗑️ Supprimer cet apprenant"):
            supprimer_apprenant(options_eleves[choix_suppr])
            st.success(f"✅ {choix_suppr} a été supprimé.")
            st.rerun()
    else:
        st.info("Aucun apprenant enregistré.")

    st.divider()
    st.subheader("🔐 Modifier mes identifiants Formateur")
    with st.form("form_profil_formateur"):
        c1, c2, c3 = st.columns(3)
        nouveau_nom = c1.text_input("Nom affiché", value=user.get("nom", ""))
        nouvel_email = c2.text_input("Identifiant / Email de connexion", value=user.get("email", ""))
        nouveau_mdp = c3.text_input("Nouveau mot de passe", value=user.get("mot_de_passe", ""), type="password")

        if st.form_submit_button("💾 Mettre à jour mon compte"):
            if nouveau_nom.strip() and nouvel_email.strip() and nouveau_mdp.strip():
                ok, resultat = mettre_a_jour_profil(
                    user["id"],
                    nouveau_nom.strip(),
                    nouvel_email.strip(),
                    nouveau_mdp.strip()
                )
                if ok and resultat:
                    if "user" in st.session_state:
                        st.session_state["user"] = resultat
                    if "utilisateur" in st.session_state:
                        st.session_state["utilisateur"] = resultat
                    st.success("✅ Vos identifiants ont été mis à jour ! Utilisez-les lors de votre prochaine connexion.")
                    st.rerun()
                else:
                    st.error(f"Erreur lors de la mise à jour : {resultat}")
            else:
                st.error("Tous les champs sont obligatoires.")
