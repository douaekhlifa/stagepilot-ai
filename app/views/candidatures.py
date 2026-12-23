import streamlit as st

from app import state
from app.ui.components import fr_date, header, section, stats
from database.db import STATUSES


def render() -> None:
    header("Candidatures", "Gardez une trace de chaque démarche, de la préparation à la réponse.")
    apps = state.applications()
    if apps:
        stats([(str(sum(a["status"] == s for a in apps)), s.lower()) for s in STATUSES])
    with st.expander("Ajouter une candidature manuellement", icon=":material/add:", expanded=not apps):
        with st.form("new-app", clear_on_submit=True):
            a, b, c = st.columns(3)
            title = a.text_input("Intitulé du stage *")
            company = b.text_input("Entreprise *")
            status = c.selectbox("Statut", STATUSES)
            notes = st.text_input("Note", placeholder="Contact, date de relance…")
            if st.form_submit_button("Ajouter", type="primary"):
                try:
                    state.db().add_application(state.uid(), title, company, None, status, notes)
                except ValueError as e:
                    st.error(str(e))
                else:
                    st.session_state.flash = "La candidature est ajoutée."
                    st.rerun()
    if not apps:
        st.markdown("Vous pouvez aussi ajouter une offre directement depuis la recherche.")
        if st.button("Rechercher un stage"):
            state.go("recherche")
        return
    wanted = st.segmented_control("Afficher", ["Toutes", *STATUSES], default="Toutes", key="app-filter") or "Toutes"
    shown = [a for a in apps if wanted == "Toutes" or a["status"] == wanted]
    section(f"{len(shown)} candidature{'s' if len(shown) > 1 else ''}")
    if not shown:
        st.markdown("Aucune candidature avec ce statut.")
    for a in shown:
        with st.container(border=True, key=f"card-app-{a['id']}"):
            left, right = st.columns([1.5, 1], gap="large")
            with left:
                m = state.match_for(a["offer_id"]) if a["offer_id"] else None
                st.markdown(f"**{a['title']}**  \n{a['company']}" + (f" · compatible à {m.score} %" if m else ""))
                st.caption(f"Créée le {fr_date(a['created_at'])}, modifiée le {fr_date(a['updated_at'])}")
                with st.container(horizontal=True):
                    if a["offer_id"] and state.offer(a["offer_id"]):
                        if st.button("Voir l'analyse", key=f"open-{a['id']}"):
                            state.open_offer(a["offer_id"])
                    if st.button("Supprimer", key=f"rm-{a['id']}", type="tertiary", icon=":material/delete:"):
                        _confirm(a)
            with right, st.form(f"app-{a['id']}", border=False):
                status = st.selectbox("Statut", STATUSES, STATUSES.index(a["status"]), key=f"st-{a['id']}")
                notes = st.text_area("Notes", a["notes"], key=f"no-{a['id']}", height=80)
                if st.form_submit_button("Enregistrer"):
                    state.db().update_application(state.uid(), a["id"], status, notes)
                    st.session_state.flash = f"Candidature mise à jour : {status.lower()}."
                    st.rerun()


@st.dialog("Supprimer cette candidature ?")
def _confirm(a: dict) -> None:
    st.markdown(f"« {a['title']} » chez {a['company']} et ses notes seront supprimées définitivement.")
    if st.button("Supprimer définitivement", type="primary"):
        state.db().delete_application(state.uid(), a["id"])
        st.session_state.flash = "La candidature est supprimée."
        st.rerun()
