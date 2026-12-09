import streamlit as st
from datetime import datetime, timezone
from modules.database import (
    lister_devoirs,
    verifier_deja_soumis,
    demarrer_ou_reprendre_session,
    enregistrer_soumission,
    televerser_fichier_excel,
    recuperer_notes_eleve
)
from modules.correcteur_qcm import corriger_qcm
from modules.correcteur_excel import corriger_fichier_excel
from modules.correcteur_td import corriger_td_pas_a_pas

st.set_page_config(page_title="Espace Apprenant", page_icon="🎓", layout="wide")

# Vérification compatible avec "user" ou "utilisateur"
user = st.session_state.get("user") or st.session_state.get("utilisateur")
if not user:
    st.warning("Veuillez vous connecter depuis la page d'accueil.")
    st.stop()

if str(user.get("role", "")).lower() not in ["eleve", "apprenant"]:
    st.error("Cet espace est réservé aux apprenants.")
    st.stop()

st.title(f"🎓 Espace Apprenant — Bienvenue {user['nom']}")

tab_devoirs, tab_notes = st.tabs(["📝 Devoirs & TD à faire", "📊 Mes Notes & Corrigés"])

# =========================================================
# ONGLET 1 : PASSAGE DES DEVOIRS, QCM ET TD PAS À PAS
# =========================================================
with tab_devoirs:
    devoirs = lister_devoirs(uniquement_actifs=True)
    if not devoirs:
        st.info("Aucune évaluation disponible pour le moment.")
    else:
        choix_titre = st.selectbox("Sélectionnez une évaluation :", [d["titre"] for d in devoirs])
        devoir = next(d for d in devoirs if d["titre"] == choix_titre)

        st.markdown(f"### {devoir['titre']}")
        if devoir.get("description"):
            st.write(devoir["description"])
        st.caption(f"⏱️ Temps alloué : **{devoir['duree_minutes']} minutes** | Type : **{devoir['type_devoir']}**")

        # 1. Vérifier si déjà rendu
        soumission_existante = verifier_deja_soumis(user["id"], devoir["id"])
        if soumission_existante:
            st.success(f"✅ Évaluation déjà soumise ({soumission_existante.get('statut_soumission', 'MANUEL')}) — Note : **{soumission_existante['note']} / 20**")
            with st.expander("Voir le détail de ma correction"):
                st.text(soumission_existante.get("feedback", ""))
            st.stop()

        # 2. Vérifier si la date limite globale est dépassée
        maintenant = datetime.now(timezone.utc)
        if devoir.get("date_limite"):
            limite_globale = datetime.fromisoformat(devoir["date_limite"].replace("Z", "+00:00"))
            if maintenant >= limite_globale:
                st.error("🔒 La date et l'heure limites de cette évaluation sont dépassées. L'accès est fermé.")
                st.stop()

        # 3. Démarrage explicite du chronomètre
        cle_session = f"session_active_{devoir['id']}"
        if cle_session not in st.session_state:
            st.warning("⚠️ Une fois démarré, le chronomètre ne peut plus être mis en pause, même si vous fermez la page.")
            if st.button("🚀 Démarrer l'épreuve maintenant", type="primary"):
                session_db = demarrer_ou_reprendre_session(user["id"], devoir["id"], devoir["duree_minutes"])
                st.session_state[cle_session] = session_db
                st.rerun()
            st.stop()

        # Récupération de l'heure de fin exacte depuis la base de données
        session_db = demarrer_ou_reprendre_session(user["id"], devoir["id"], devoir["duree_minutes"])
        fin_prevue = datetime.fromisoformat(session_db["fin_prevue"].replace("Z", "+00:00"))

        # Fonction de soumission automatique ou manuelle
        def valider_et_enregistrer(statut="MANUEL"):
            type_d = devoir["type_devoir"]
            if type_d == "QCM":
                questions = devoir.get("bareme_qcm") or []
                reponses_eleve = {i: st.session_state.get(f"q_{devoir['id']}_{i}") for i in range(len(questions))}
                note, feedback = corriger_qcm(questions, reponses_eleve)
                enregistrer_soumission(user["id"], devoir["id"], note, feedback, statut=statut)

            elif type_d == "TD_PAS_A_PAS":
                etapes = devoir.get("bareme_qcm") or []
                reponses_td = {i: st.session_state.get(f"td_{devoir['id']}_{i}", "") for i in range(len(etapes))}
                note, feedback = corriger_td_pas_a_pas(etapes, reponses_td)
                enregistrer_soumission(user["id"], devoir["id"], note, feedback, statut=statut)

            elif type_d == "EXCEL":
                fichier = st.session_state.get(f"excel_upload_{devoir['id']}")
                if fichier is not None:
                    contenu = fichier.getvalue()
                    note, feedback = corriger_fichier_excel(contenu, devoir["titre"])
                    url_f = televerser_fichier_excel(user["id"], devoir["id"], fichier.name, contenu)
                    enregistrer_soumission(user["id"], devoir["id"], note, feedback, fichier_url=url_f, statut=statut)
                else:
                    enregistrer_soumission(
                        user["id"],
                        devoir["id"],
                        0.0,
                        "⏱️ Temps écoulé avant le dépôt du fichier Excel.",
                        statut="AUTO_EXPIRATION"
                    )

        # 4. Compte à rebours en temps réel
        @st.fragment(run_every=1)
        def afficher_chronometre():
            reste = (fin_prevue - datetime.now(timezone.utc)).total_seconds()
            if reste <= 0:
                st.error("⏰ Temps écoulé ! Soumission et fermeture automatiques en cours...")
                valider_et_enregistrer(statut="AUTO_EXPIRATION")
                st.rerun()
            else:
                mins, secs = divmod(int(reste), 60)
                if mins < 3:
                    st.error(f"⏳ Temps restant : **{mins:02d}:{secs:02d}** — Dépêchez-vous !")
                else:
                    st.info(f"⏳ Temps restant : **{mins:02d}:{secs:02d}**")

        afficher_chronometre()
        st.divider()

        # =========================================================
        # AFFICHAGE SELON LE TYPE D'ÉVALUATION
        # =========================================================

        # CAS A : QCM EN LIGNE
        if devoir["type_devoir"] == "QCM":
            questions = devoir.get("bareme_qcm") or []
            for idx, q in enumerate(questions):
                with st.container(border=True):
                    st.markdown(f"**Question {idx + 1} :** {q['question']}")
                    st.radio(
                        "Choisissez votre réponse :",
                        q["options"],
                        key=f"q_{devoir['id']}_{idx}",
                        index=None
                    )
            if st.button("✅ Soumettre mes réponses QCM", type="primary"):
                valider_et_enregistrer(statut="MANUEL")
                st.rerun()

        # CAS B : TRAVAIL DIRIGÉ GUIDÉ PAS À PAS
        elif devoir["type_devoir"] == "TD_PAS_A_PAS":
            st.info("📋 Suivez les instructions étape par étape sur votre logiciel, puis saisissez uniquement vos résultats finaux dans les cases correspondantes.")
            etapes = devoir.get("bareme_qcm") or []
            for idx, etape in enumerate(etapes):
                with st.container(border=True):
                    st.markdown(f"### {etape['titre']} *({etape.get('points', 5)} pts)*")
                    st.write(etape["consigne"])
                    st.text_input(
                        f"Votre résultat pour l'étape {idx + 1} :",
                        key=f"td_{devoir['id']}_{idx}",
                        placeholder="Saisissez votre résultat ici..."
                    )
            if st.button("✅ Valider et soumettre mon Travail Dirigé", type="primary"):
                valider_et_enregistrer(statut="MANUEL")
                st.rerun()

        # CAS C : DÉPÔT DE FICHIER EXCEL (.xlsx)
        elif devoir["type_devoir"] == "EXCEL":
            st.file_uploader(
                "Déposez votre fichier Excel complété (.xlsx) avant la fin du chronomètre :",
                type=["xlsx"],
                key=f"excel_upload_{devoir['id']}"
            )
            if st.button("✅ Envoyer et corriger mon fichier Excel", type="primary"):
                if st.session_state.get(f"excel_upload_{devoir['id']}") is None:
                    st.warning("Veuillez d'abord sélectionner votre fichier .xlsx.")
                else:
                    valider_et_enregistrer(statut="MANUEL")
                    st.rerun()

# =========================================================
# ONGLET 2 : HISTORIQUE DES NOTES DE L'APPRENANT
# =========================================================
with tab_notes:
    st.subheader("Mes résultats enregistrés")
    notes = recuperer_notes_eleve(user["id"])
    if not notes:
        st.info("Vous n'avez pas encore de note enregistrée.")
    else:
        for n in notes:
            titre_d = n["devoirs"]["titre"] if n.get("devoirs") else "Évaluation"
            with st.expander(f"📄 {titre_d} — Note : {n['note']} / 20 ({n.get('statut_soumission', 'MANUEL')})"):
                st.write(f"**Date de soumission :** {n['date_envoi'][:16].replace('T', ' ')}")
                st.text(n.get("feedback", ""))
