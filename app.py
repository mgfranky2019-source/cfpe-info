import streamlit as st
from modules.database import verifier_connexion, inscrire_apprenant

st.set_page_config(page_title="Plateforme Scolaire", page_icon="🎓", layout="wide")

if "utilisateur" not in st.session_state:
    st.session_state["utilisateur"] = None

st.title("🎓 Plateforme Pédagogique & Évaluations Automatisées - CFPE")

if st.session_state["utilisateur"] is None:
    tab1, tab2 = st.tabs(["🔐 Se connecter", "📝 Créer un compte Apprenant"])

    with tab1:
        with st.form("form_login"):
            email = st.text_input("Adresse Email")
            mdp = st.text_input("Mot de passe", type="password")
            submit = st.form_submit_button("Connexion", type="primary")
            if submit:
                user = verifier_connexion(email.strip(), mdp.strip())
                if user:
                    st.session_state["utilisateur"] = user
                    st.rerun()
                else:
                    st.error("Email ou mot de passe incorrect.")

    with tab2:
        with st.form("form_register"):
            nom = st.text_input("Nom et Prénom")
            new_email = st.text_input("Email")
            new_mdp = st.text_input("Mot de passe", type="password")
            reg = st.form_submit_button("S'inscrire")
            if reg and nom and new_email and new_mdp:
                ok, msg = inscrire_apprenant(nom.strip(), new_email.strip(), new_mdp.strip())
                if ok:
                    st.success(msg + " Vous pouvez maintenant vous connecter.")
                else:
                    st.error(msg)
else:
    user = st.session_state["utilisateur"]
    st.sidebar.success(f"Connecté : {user['nom_complet']} ({user['role'].upper()})")
    if st.sidebar.button("Se déconnecter"):
        st.session_state["utilisateur"] = None
        st.rerun()

    st.info("👈 Utilisez le menu latéral gauche pour accéder à votre espace (**Espace Apprenant** ou **Espace Formateur**).")
