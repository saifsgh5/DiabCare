from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from .decorators import role_required
from .forms import (
    LoginForm,
    PatientRegistrationForm,
    SecretaryRegistrationForm,
    DoctorRegistrationForm,
    PatientProfileForm,
    RendezVousForm,
    ResultatAnalyseForm,
    OrdonnanceForm,
    SecretaryRdvDecisionForm,
    DemandeCNAMPatientForm,
    DemandeCNAMSecretaryForm,
    PaiementPatientForm,
    PaiementSecretaireForm,
)
from .models import User, RendezVous, ResultatAnalyse, Ordonnance, DemandeCNAM, Paiement


def _secretary_context(section: str, **extra):
    """Compteurs + section active pour la navigation secrétaire."""
    ctx = {
        "sec_section": section,
        "sec_count_rdv": RendezVous.objects.filter(statut="en_attente").count(),
        "sec_count_cnam": DemandeCNAM.objects.filter(statut=DemandeCNAM.Statut.EN_ATTENTE).count(),
        "sec_count_patients": User.objects.filter(role=User.Role.PATIENT, is_active=True).count(),
        "sec_count_rdv_done": RendezVous.objects.exclude(statut="en_attente").count(),
        "sec_count_paiements": Paiement.objects.filter(
            statut__in=[Paiement.Statut.EN_ATTENTE, Paiement.Statut.DECLARE]
        ).count(),
    }
    ctx.update(extra)
    return ctx


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("patients:login")
    if request.user.role == User.Role.PATIENT:
        return redirect("patients:patient_dashboard")
    if request.user.role == User.Role.SECRETARY:
        return redirect("patients:secretary_dashboard")
    if request.user.role == User.Role.DOCTOR:
        return redirect("patients:doctor_dashboard")
    if request.user.is_staff:
        return redirect("admin:index")
    return redirect("patients:patient_dashboard")


def register_patient(request):
    if request.user.is_authenticated:
        return redirect("patients:dashboard")
    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Compte créé. Vous pouvez vous connecter.")
            return redirect("patients:login")
    else:
        form = PatientRegistrationForm()
    return render(request, "patients/register.html", {"form": form})


def register_doctor(request):
    if request.user.is_authenticated:
        return redirect("patients:dashboard")
    if request.method == "POST":
        form = DoctorRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Compte médecin créé. Connectez-vous avec votre e-mail et mot de passe.")
            return redirect("patients:login")
    else:
        form = DoctorRegistrationForm()
    return render(request, "patients/register_doctor.html", {"form": form})


def register_secretary(request):
    if request.user.is_authenticated:
        return redirect("patients:dashboard")
    if request.method == "POST":
        form = SecretaryRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Compte secrétaire créé. Connectez-vous avec votre e-mail et mot de passe.")
            return redirect("patients:login")
    else:
        form = SecretaryRegistrationForm()
    return render(request, "patients/register_secretary.html", {"form": form})


class DiabCareLoginView(LoginView):
    form_class = LoginForm
    template_name = "patients/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy("patients:dashboard")


def logout_view(request):
    logout(request)
    return redirect("patients:login")


@role_required(User.Role.PATIENT)
def patient_dashboard(request):
    rdvs = RendezVous.objects.filter(patient=request.user)
    ordonnances = Ordonnance.objects.filter(patient=request.user)[:10]
    demandes_cnam = DemandeCNAM.objects.filter(patient=request.user)[:5]
    paiements = (
        Paiement.objects.filter(patient=request.user)
        .select_related("ordonnance", "rendez_vous")
        .order_by("-date_creation")
    )
    paiements_a_regler = paiements.filter(
        statut__in=[Paiement.Statut.EN_ATTENTE, Paiement.Statut.DECLARE]
    )
    return render(
        request,
        "patients/patient_dashboard.html",
        {
            "rdvs": rdvs,
            "ordonnances": ordonnances,
            "demandes_cnam": demandes_cnam,
            "paiements": paiements[:5],
            "paiements_a_regler": paiements_a_regler,
        },
    )


@role_required(User.Role.PATIENT)
def patient_profile_edit(request):
    if request.method == "POST":
        form = PatientProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour.")
            return redirect("patients:patient_dashboard")
    else:
        form = PatientProfileForm(instance=request.user)
    return render(request, "patients/patient_profile_edit.html", {"form": form})


@role_required(User.Role.PATIENT)
def patient_ordonnance_view(request, pk):
    ordonnance = get_object_or_404(Ordonnance, pk=pk, patient=request.user)

    def _lines(text):
        return [line.strip() for line in (text or "").splitlines() if line.strip()]

    context = {
        "ordonnance": ordonnance,
        "patient": ordonnance.patient,
        "rdv": ordonnance.rendez_vous,
        "medicaments_lines": _lines(ordonnance.medicaments),
        "examens_lines": _lines(ordonnance.contenu),
        "reco_lines": _lines(ordonnance.instructions),
        # Démo: entête médecin (à rendre dynamique plus tard si besoin)
        "doctor_display_name": (
            ordonnance.medecin.get_full_name() if ordonnance.medecin else "Dr. Saif Sghairi"
        ),
        "doctor_specialite": "Médecin spécialiste — Endocrinologie & Diabétologie",
        "doctor_cabinet": "Cabinet médical, 12 Rue de la République, Tunis",
        "doctor_tel": "+216 71 123 456",
    }
    return render(request, "patients/ordonnance_print.html", context)


@role_required(User.Role.PATIENT)
def patient_rdv_create(request):
    if request.method == "POST":
        form = RendezVousForm(request.POST)
        if form.is_valid():
            rdv = form.save(commit=False)
            rdv.patient = request.user
            rdv.save()
            messages.success(request, "Demande de rendez-vous envoyée.")
            return redirect("patients:patient_dashboard")
    else:
        form = RendezVousForm()
    return render(request, "patients/rdv_form.html", {"form": form})


@role_required(User.Role.PATIENT)
def patient_analyses_create(request, pk):
    rdv = get_object_or_404(RendezVous, pk=pk, patient=request.user)
    if rdv.statut != "accepte":
        messages.error(request, "Vous ne pouvez saisir les analyses qu'après acceptation du rendez-vous.")
        return redirect("patients:patient_dashboard")
    if rdv.resultats.exists():
        messages.info(request, "Les analyses pour ce rendez-vous sont déjà enregistrées.")
        return redirect("patients:patient_dashboard")
    if request.method == "POST":
        form = ResultatAnalyseForm(request.POST)
        if form.is_valid():
            r = form.save(commit=False)
            r.patient = request.user
            r.rendez_vous = rdv
            r.save()
            messages.success(request, "Résultats d'analyses enregistrés.")
            return redirect("patients:patient_dashboard")
    else:
        form = ResultatAnalyseForm()
    return render(
        request,
        "patients/analyses_form.html",
        {"form": form, "rdv": rdv},
    )


@role_required(User.Role.PATIENT)
def patient_cnam(request):
    demandes = DemandeCNAM.objects.filter(patient=request.user)
    en_attente = demandes.filter(statut=DemandeCNAM.Statut.EN_ATTENTE).exists()

    if request.method == "POST":
        if en_attente:
            messages.warning(
                request,
                "Vous avez déjà une demande CNAM en attente. Attendez le traitement par la secrétaire.",
            )
            return redirect("patients:patient_cnam")
        form = DemandeCNAMPatientForm(request.POST)
        if form.is_valid():
            demande = form.save(commit=False)
            demande.patient = request.user
            demande.save()
            messages.success(
                request,
                "Demande CNAM envoyée. La secrétaire complétera votre dossier puis vous pourrez l'imprimer.",
            )
            return redirect("patients:patient_cnam")
    else:
        form = DemandeCNAMPatientForm() if not en_attente else None

    return render(
        request,
        "patients/patient_cnam.html",
        {"demandes": demandes, "form": form, "en_attente": en_attente},
    )


@role_required(User.Role.PATIENT)
def patient_cnam_print(request, pk):
    demande = get_object_or_404(DemandeCNAM, pk=pk, patient=request.user)
    if not demande.peut_imprimer:
        messages.error(request, "Cette demande n'est pas encore disponible à l'impression.")
        return redirect("patients:patient_cnam")
    return render(
        request,
        "patients/cnam_print.html",
        {
            "demande": demande,
            "patient": demande.patient,
            "cabinet_nom": "Cabinet DiabCare — Dr. Saif Sghairi",
            "cabinet_adresse": "12 Rue de la République, Tunis, Tunisie",
            "cabinet_tel": "+216 71 123 456",
        },
    )


@role_required(User.Role.SECRETARY)
def secretary_dashboard(request):
    pending_qs = RendezVous.objects.filter(statut="en_attente").select_related("patient")
    cnam_qs = DemandeCNAM.objects.filter(statut=DemandeCNAM.Statut.EN_ATTENTE).select_related("patient")
    ctx = _secretary_context(
        "dashboard",
        pending_preview=pending_qs[:5],
        cnam_preview=cnam_qs[:5],
    )
    return render(request, "patients/secretary_dashboard.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_rdv_pending(request):
    pending = RendezVous.objects.filter(statut="en_attente").select_related("patient")
    ctx = _secretary_context("rdv_pending", pending=pending)
    return render(request, "patients/secretary_rdv_pending.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_rdv_history(request):
    rdvs = (
        RendezVous.objects.exclude(statut="en_attente")
        .select_related("patient", "accepte_par")
        .order_by("-date_demande")[:100]
    )
    ctx = _secretary_context("rdv_history", rdvs=rdvs)
    return render(request, "patients/secretary_rdv_history.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_cnam_list(request):
    cnam_pending = DemandeCNAM.objects.filter(statut=DemandeCNAM.Statut.EN_ATTENTE).select_related(
        "patient"
    )
    cnam_done = (
        DemandeCNAM.objects.filter(statut=DemandeCNAM.Statut.ENVOYE)
        .select_related("patient", "traite_par")
        .order_by("-date_envoi")[:20]
    )
    ctx = _secretary_context("cnam", cnam_pending=cnam_pending, cnam_done=cnam_done)
    return render(request, "patients/secretary_cnam_list.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_patients(request):
    patients = User.objects.filter(role=User.Role.PATIENT, is_active=True).order_by("nom", "prenom")
    ctx = _secretary_context("patients", patients=patients)
    return render(request, "patients/secretary_patients.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_cnam_traiter(request, pk):
    demande = get_object_or_404(DemandeCNAM, pk=pk, statut=DemandeCNAM.Statut.EN_ATTENTE)
    if request.method == "POST":
        form = DemandeCNAMSecretaryForm(request.POST, instance=demande)
        if form.is_valid():
            demande = form.save(commit=False)
            demande.statut = DemandeCNAM.Statut.ENVOYE
            demande.traite_par = request.user
            demande.date_envoi = timezone.now()
            demande.save()
            messages.success(
                request,
                f"Dossier CNAM envoyé à {demande.patient.get_full_name()}. Le patient peut l'imprimer.",
            )
            return redirect("patients:secretary_cnam_list")
    else:
        form = DemandeCNAMSecretaryForm(
            instance=demande,
            initial={
                "medecin_prescripteur": "Dr. Saif Sghairi",
                "code_organisme": "CNAM",
                "num_carte_cnam": demande.num_carte_patient,
                "diagnostic": demande.patient.get_type_diabete_display(),
            },
        )
    ctx = _secretary_context("cnam", demande=demande, form=form)
    return render(request, "patients/secretary_cnam.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_rdv_accept(request, pk):
    rdv = get_object_or_404(RendezVous, pk=pk, statut="en_attente")
    if request.method == "POST":
        form = SecretaryRdvDecisionForm(request.POST)
        if form.is_valid():
            rdv.statut = "accepte"
            rdv.date_confirmee = form.cleaned_data["date_confirmee"]
            rdv.accepte_par = request.user
            rdv.save()
            messages.success(request, "Rendez-vous accepté. Le patient peut saisir ses analyses.")
            return redirect("patients:secretary_dashboard")
    else:
        form = SecretaryRdvDecisionForm()
    return render(request, "patients/secretary_accept.html", {"rdv": rdv, "form": form})


@role_required(User.Role.SECRETARY)
def secretary_rdv_refuse(request, pk):
    rdv = get_object_or_404(RendezVous, pk=pk, statut="en_attente")
    if request.method == "POST":
        rdv.statut = "annule"
        rdv.save()
        messages.warning(request, "Rendez-vous annulé.")
        return redirect("patients:secretary_dashboard")
    return render(request, "patients/secretary_refuse_confirm.html", {"rdv": rdv})


def _doctor_confirmed_rdvs():
    return (
        RendezVous.objects.filter(statut="accepte", date_confirmee__isnull=False)
        .select_related("patient")
        .prefetch_related("resultats", "ordonnances")
        .order_by("date_confirmee")
    )


def _doctor_stats(rdvs):
    rdv_list = list(rdvs)
    return {
        "doc_count_total": len(rdv_list),
        "doc_count_pending_rx": sum(1 for r in rdv_list if not r.ordonnances.exists()),
        "doc_count_analyses_ok": sum(1 for r in rdv_list if r.resultats.exists()),
        "doc_count_rx_done": sum(1 for r in rdv_list if r.ordonnances.exists()),
    }


@role_required(User.Role.DOCTOR)
def doctor_dashboard(request):
    confirmed_rdvs = _doctor_confirmed_rdvs()
    ctx = {"rdvs": confirmed_rdvs, **_doctor_stats(confirmed_rdvs)}
    return render(request, "patients/doctor_dashboard.html", ctx)


@role_required(User.Role.DOCTOR)
def doctor_rdv_detail(request, pk):
    rdv = get_object_or_404(
        RendezVous.objects.select_related("patient").prefetch_related("resultats", "ordonnances"),
        pk=pk,
        statut="accepte",
    )
    analyses = rdv.resultats.all()
    for a in analyses:
        if not a.lu_par_medecin:
            a.lu_par_medecin = True
            a.save(update_fields=["lu_par_medecin"])
    ordonnance_form = None
    existing = rdv.ordonnances.first()
    if request.method == "POST" and not existing:
        if not analyses.exists():
            messages.error(request, "Aucune analyse enregistrée pour ce rendez-vous.")
            return redirect("patients:doctor_rdv_detail", pk=pk)
        ordonnance_form = OrdonnanceForm(request.POST)
        if ordonnance_form.is_valid():
            o = ordonnance_form.save(commit=False)
            o.patient = rdv.patient
            o.medecin = request.user
            o.rendez_vous = rdv
            o.save()
            rdv.statut = "termine"
            rdv.save(update_fields=["statut"])
            Paiement.objects.get_or_create(
                ordonnance=o,
                defaults={
                    "patient": rdv.patient,
                    "rendez_vous": rdv,
                    "montant": Paiement.TARIF_CONSULTATION_PAR_DEFAUT,
                },
            )
            messages.success(
                request,
                "Ordonnance publiée. Le patient pourra la consulter et procéder au paiement.",
            )
            return redirect("patients:doctor_dashboard")
    elif not existing and analyses.exists():
        ordonnance_form = OrdonnanceForm()
    return render(
        request,
        "patients/doctor_rdv_detail.html",
        {
            "rdv": rdv,
            "analyses": analyses,
            "ordonnance_form": ordonnance_form,
            "existing_ordonnance": existing,
        },
    )


# Anciennes URLs publiques — redirection vers connexion obligatoire
def visit_doctor_dashboard(request):
    if request.user.is_authenticated and request.user.role == User.Role.DOCTOR:
        return redirect("patients:doctor_dashboard")
    messages.info(request, "Connectez-vous avec votre compte médecin pour accéder aux consultations.")
    return redirect("patients:login")


def visit_doctor_rdv_detail(request, pk):
    if request.user.is_authenticated and request.user.role == User.Role.DOCTOR:
        return redirect("patients:doctor_rdv_detail", pk=pk)
    return redirect("patients:login")


@role_required(User.Role.DOCTOR)
def doctor_patients(request):
    patients = User.objects.filter(role=User.Role.PATIENT, is_active=True).order_by("nom", "prenom")
    return render(request, "patients/doctor_patients.html", {"patients": patients})


@role_required(User.Role.PATIENT)
def patient_paiement(request, pk):
    """Le patient déclare son intention de payer pour une ordonnance donnée."""
    ordonnance = get_object_or_404(Ordonnance, pk=pk, patient=request.user)
    paiement, _ = Paiement.objects.get_or_create(
        ordonnance=ordonnance,
        defaults={
            "patient": request.user,
            "rendez_vous": ordonnance.rendez_vous,
            "montant": Paiement.TARIF_CONSULTATION_PAR_DEFAUT,
        },
    )

    if paiement.statut == Paiement.Statut.RECU:
        messages.info(request, "Ce paiement a déjà été reçu par la secrétaire.")
        return redirect("patients:patient_dashboard")

    if request.method == "POST":
        form = PaiementPatientForm(request.POST, instance=paiement)
        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.statut = Paiement.Statut.DECLARE
            paiement.methode = Paiement.Methode.CARTE
            paiement.date_declaration = timezone.now()
            paiement.save()
            messages.success(
                request,
                "Paiement par carte enregistré. La secrétaire validera l'encaissement.",
            )
            return redirect("patients:patient_dashboard")
    else:
        initial = {
            "carte_titulaire": paiement.carte_titulaire or request.user.get_full_name(),
            "carte_expiration": paiement.carte_expiration,
        }
        form = PaiementPatientForm(instance=paiement, initial=initial)

    return render(
        request,
        "patients/patient_paiement.html",
        {
            "ordonnance": ordonnance,
            "paiement": paiement,
            "form": form,
        },
    )


@role_required(User.Role.SECRETARY)
def secretary_paiements_list(request):
    paiements_a_traiter = (
        Paiement.objects.filter(
            statut__in=[Paiement.Statut.DECLARE, Paiement.Statut.EN_ATTENTE]
        )
        .select_related("patient", "ordonnance")
        .order_by("statut", "-date_declaration", "-date_creation")
    )
    paiements_recus = (
        Paiement.objects.filter(statut=Paiement.Statut.RECU)
        .select_related("patient", "ordonnance", "recu_par")
        .order_by("-date_paiement")[:30]
    )
    ctx = _secretary_context(
        "paiements",
        paiements_a_traiter=paiements_a_traiter,
        paiements_recus=paiements_recus,
    )
    return render(request, "patients/secretary_paiements_list.html", ctx)


@role_required(User.Role.SECRETARY)
def secretary_paiement_recevoir(request, pk):
    paiement = get_object_or_404(
        Paiement.objects.select_related("patient", "ordonnance"),
        pk=pk,
    )
    if paiement.statut == Paiement.Statut.RECU:
        messages.info(request, "Ce paiement a déjà été enregistré.")
        return redirect("patients:secretary_paiements_list")

    if request.method == "POST":
        form = PaiementSecretaireForm(request.POST, instance=paiement)
        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.statut = Paiement.Statut.RECU
            paiement.recu_par = request.user
            paiement.date_paiement = timezone.now()
            paiement.save()
            messages.success(
                request,
                f"Paiement de {paiement.montant} TND enregistré pour {paiement.patient.get_full_name()}.",
            )
            return redirect("patients:secretary_paiements_list")
    else:
        form = PaiementSecretaireForm(instance=paiement)

    ctx = _secretary_context("paiements", paiement=paiement, form=form)
    return render(request, "patients/secretary_paiement_recevoir.html", ctx)


@role_required(User.Role.DOCTOR)
def doctor_patient_detail(request, pk):
    patient = get_object_or_404(User, pk=pk, role=User.Role.PATIENT, is_active=True)
    analyses = ResultatAnalyse.objects.filter(patient=patient).order_by("-date_analyse")
    ordonnances = (
        Ordonnance.objects.filter(patient=patient)
        .select_related("medecin", "rendez_vous")
        .order_by("-date_emission")
    )
    rdvs = RendezVous.objects.filter(patient=patient).order_by("-date_demande")
    return render(
        request,
        "patients/doctor_patient_detail.html",
        {
            "patient": patient,
            "analyses": analyses,
            "ordonnances": ordonnances,
            "rdvs": rdvs,
        },
    )
