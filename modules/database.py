import streamlit as st
from supabase import create_client, Client
from datetime import datetime, timedelta, timezone

@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_supabase()

# --- AUTHENTIFICATION ---
def verifier_connexion(email, mot_de_passe):
    res = supabase.table("utilisateurs").select("*").eq("email", email).eq("mot_de_passe", mot_de_passe).execute()
    return res.data[0] if res.data else None

def mettre_a_jour_profil(user_id, nouveau_nom, nouvel_email, nouveau_mdp):
    try:
        res = supabase.table("utilisateurs").update({
            "nom": nouveau_nom,
            "nom_complet": nouveau_nom,
            "email": nouvel_email,
            "mot_de_passe": nouveau_mdp
        }).eq("id", user_id).execute()
        return True, res.data[0] if res.data else None
    except Exception as e:
        return False, str(e)

def inscrire_eleve(nom, email, mot_de_passe):
    try:
        res = supabase.table("utilisateurs").insert({
            "nom": nom, "email": email, "mot_de_passe": mot_de_passe, "role": "apprenant"
        }).execute()
        return True, "Compte créé avec succès !"
    except Exception as e:
        return False, f"Erreur (email peut-être déjà utilisé) : {e}"

# --- GESTION MASSIVE DES APPRENANTS ---
def importer_apprenants_lot(liste_utilisateurs):
    ajoutes = 0
    ignores = 0
    for u in liste_utilisateurs:
        try:
            existe = supabase.table("utilisateurs").select("id").eq("email", u["email"]).execute()
            if not existe.data:
                supabase.table("utilisateurs").insert({
                    "nom": u["nom"],
                    "nom_complet": u["nom"],
                    "email": u["email"],
                    "mot_de_passe": str(u["mot_de_passe"]),
                    "role": "apprenant"
                }).execute()
                ajoutes += 1
            else:
                ignores += 1
        except Exception as e:
            st.error(f"Erreur Supabase : {e}")
            ignores += 1
    return ajoutes, ignores

def lister_tous_les_apprenants():
    res = supabase.table("utilisateurs").select("id, nom, email, mot_de_passe").eq("role", "apprenant").order("nom").execute()
    return res.data

def supprimer_apprenant(eleve_id):
    supabase.table("sessions_devoirs").delete().eq("eleve_id", eleve_id).execute()
    supabase.table("soumissions").delete().eq("eleve_id", eleve_id).execute()
    return supabase.table("utilisateurs").delete().eq("id", eleve_id).execute()

def lister_tous_les_apprenants():
    res = supabase.table("utilisateurs").select("id, nom, email, mot_de_passe").eq("role", "apprenant").order("nom").execute()
    return res.data

# --- GESTION DES DEVOIRS & TD ---
def lister_devoirs(uniquement_actifs=True):
    query = supabase.table("devoirs").select("*")
    if uniquement_actifs:
        query = query.eq("actif", True)
    res = query.order("created_at", desc=True).execute()
    return res.data

def creer_devoir(titre, description, type_devoir, duree_minutes, date_limite_iso=None, bareme_qcm=None):
    data = {
        "titre": titre,
        "description": description,
        "type_devoir": type_devoir,
        "duree_minutes": int(duree_minutes),
        "date_limite": date_limite_iso,
        "bareme_qcm": bareme_qcm,
        "actif": True
    }
    return supabase.table("devoirs").insert(data).execute()

def basculer_statut_devoir(devoir_id, nouvel_etat: bool):
    return supabase.table("devoirs").update({"actif": nouvel_etat}).eq("id", devoir_id).execute()

# --- GESTION DU CHRONOMÈTRE EN BASE ---
def demarrer_ou_reprendre_session(eleve_id, devoir_id, duree_minutes):
    res = supabase.table("sessions_devoirs").select("*").eq("eleve_id", eleve_id).eq("devoir_id", devoir_id).execute()
    if res.data:
        return res.data[0]
    maintenant = datetime.now(timezone.utc)
    fin_prevue = maintenant + timedelta(minutes=int(duree_minutes))
    nouvelle_session = {
        "eleve_id": eleve_id,
        "devoir_id": devoir_id,
        "debut_at": maintenant.isoformat(),
        "fin_prevue": fin_prevue.isoformat(),
        "est_cloture": False
    }
    ins = supabase.table("sessions_devoirs").insert(nouvelle_session).execute()
    return ins.data[0]

# --- SOUMISSIONS & FICHIERS ---
def verifier_deja_soumis(eleve_id, devoir_id):
    res = supabase.table("soumissions").select("*").eq("eleve_id", eleve_id).eq("devoir_id", devoir_id).execute()
    return res.data[0] if res.data else None

def televerser_fichier_excel(eleve_id, devoir_id, nom_fichier, contenu_bytes):
    chemin_stockage = f"devoir_{devoir_id}/eleve_{eleve_id}_{nom_fichier}"
    supabase.storage.from_("devoirs_eleves").upload(
        path=chemin_stockage,
        file=contenu_bytes,
        file_options={"content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "upsert": "true"}
    )
    return supabase.storage.from_("devoirs_eleves").get_public_url(chemin_stockage)

def enregistrer_soumission(eleve_id, devoir_id, note, feedback, fichier_url="", statut="MANUEL"):
    supabase.table("sessions_devoirs").update({"est_cloture": True}).eq("eleve_id", eleve_id).eq("devoir_id", devoir_id).execute()
    data = {
        "eleve_id": eleve_id,
        "devoir_id": devoir_id,
        "note": note,
        "feedback": feedback,
        "fichier_url": fichier_url,
        "statut_soumission": statut
    }
    return supabase.table("soumissions").insert(data).execute()

def recuperer_notes_eleve(eleve_id):
    res = supabase.table("soumissions").select("*, devoirs(titre, type_devoir)").eq("eleve_id", eleve_id).order("date_envoi", desc=True).execute()
    return res.data

def recuperer_toutes_soumissions():
    res = supabase.table("soumissions").select("*, utilisateurs!soumissions_apprenant_id_fkey(nom, email), devoirs(titre)").order("date_envoi", desc=True).execute()
    return res.data

inscrire_apprenant = inscrire_eleve
