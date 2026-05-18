from django.urls import path

from . import views

app_name = "patients"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.DiabCareLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("inscription/", views.register_patient, name="register"),
    path("inscription/medecin/", views.register_doctor, name="register_doctor"),
    path("inscription/secretaire/", views.register_secretary, name="register_secretary"),
    path("patient/", views.patient_dashboard, name="patient_dashboard"),
    path("patient/profil/", views.patient_profile_edit, name="patient_profile_edit"),
    path("patient/ordonnance/<int:pk>/", views.patient_ordonnance_view, name="patient_ordonnance_view"),
    path("patient/rdv/nouveau/", views.patient_rdv_create, name="patient_rdv_create"),
    path("patient/rdv/<int:pk>/analyses/", views.patient_analyses_create, name="patient_analyses"),
    path("patient/cnam/", views.patient_cnam, name="patient_cnam"),
    path("patient/cnam/<int:pk>/imprimer/", views.patient_cnam_print, name="patient_cnam_print"),
    path("patient/paiement/<int:pk>/", views.patient_paiement, name="patient_paiement"),
    path("secretaire/", views.secretary_dashboard, name="secretary_dashboard"),
    path("secretaire/rdv/attente/", views.secretary_rdv_pending, name="secretary_rdv_pending"),
    path("secretaire/rdv/historique/", views.secretary_rdv_history, name="secretary_rdv_history"),
    path("secretaire/cnam/", views.secretary_cnam_list, name="secretary_cnam_list"),
    path("secretaire/patients/", views.secretary_patients, name="secretary_patients"),
    path("secretaire/paiements/", views.secretary_paiements_list, name="secretary_paiements_list"),
    path(
        "secretaire/paiements/<int:pk>/recevoir/",
        views.secretary_paiement_recevoir,
        name="secretary_paiement_recevoir",
    ),
    path("secretaire/cnam/<int:pk>/traiter/", views.secretary_cnam_traiter, name="secretary_cnam_traiter"),
    path("secretaire/rdv/<int:pk>/accepter/", views.secretary_rdv_accept, name="secretary_rdv_accept"),
    path("secretaire/rdv/<int:pk>/refuser/", views.secretary_rdv_refuse, name="secretary_rdv_refuse"),
    path("medecin/", views.doctor_dashboard, name="doctor_dashboard"),
    path("medecin/patients/", views.doctor_patients, name="doctor_patients"),
    path("medecin/patients/<int:pk>/", views.doctor_patient_detail, name="doctor_patient_detail"),
    path("medecin/rdv/<int:pk>/", views.doctor_rdv_detail, name="doctor_rdv_detail"),
    # accès public (visiteur)
    path("visite/medecin/", views.visit_doctor_dashboard, name="visit_doctor_dashboard"),
    path("visite/medecin/rdv/<int:pk>/", views.visit_doctor_rdv_detail, name="visit_doctor_rdv_detail"),
]
