from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'email est obligatoire")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        PATIENT = "patient", "Patient"
        SECRETARY = "secretary", "Secrétaire"
        DOCTOR = "doctor", "Médecin"
        ADMIN = "admin", "Administrateur"

    email = models.EmailField(unique=True, verbose_name="Email")
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PATIENT,
        verbose_name="Rôle",
    )
    nom = models.CharField(max_length=100, verbose_name="Nom")
    prenom = models.CharField(max_length=100, verbose_name="Prénom")
    telephone = models.CharField(max_length=20, verbose_name="Téléphone")
    adresse = models.TextField(blank=True, verbose_name="Adresse")
    date_naissance = models.DateField(null=True, blank=True, verbose_name="Date de naissance")

    SEXE_CHOICES = [("M", "Masculin"), ("F", "Féminin")]
    sexe = models.CharField(
        max_length=1, choices=SEXE_CHOICES, default="M", blank=True, verbose_name="Sexe"
    )

    TYPE_DIABETE_CHOICES = [
        ("type1", "Diabète type 1"),
        ("type2", "Diabète type 2"),
        ("gestationnel", "Diabète gestationnel"),
        ("autre", "Autre"),
        ("non_diagnostique", "Non diagnostiqué"),
    ]
    type_diabete = models.CharField(
        max_length=20,
        choices=TYPE_DIABETE_CHOICES,
        default="non_diagnostique",
        blank=True,
        verbose_name="Type de diabète",
    )

    photo = models.ImageField(upload_to="users/photos/", null=True, blank=True)
    date_inscription = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nom", "prenom", "telephone"]

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        return f"{self.prenom} {self.nom} ({self.email})"

    def get_full_name(self):
        return f"{self.prenom} {self.nom}"

    def get_short_name(self):
        return self.prenom

    @property
    def is_patient(self):
        return self.role == self.Role.PATIENT

    @property
    def is_secretary(self):
        return self.role == self.Role.SECRETARY

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR


class RendezVous(models.Model):
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="rendez_vous",
        limit_choices_to={"role": User.Role.PATIENT},
    )

    STATUT_CHOICES = [
        ("en_attente", "En attente"),
        ("accepte", "Accepté"),
        ("refuse", "Refusé"),
        ("annule", "Annulé"),
        ("termine", "Terminé"),
    ]
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="en_attente")

    MOTIF_CHOICES = [
        ("consultation_initiale", "Consultation initiale"),
        ("suivi_regulier", "Suivi régulier"),
        ("urgence", "Urgence"),
        ("resultats", "Discussion des résultats"),
        ("renouvellement", "Renouvellement ordonnance"),
        ("autre", "Autre"),
    ]
    motif = models.CharField(max_length=30, choices=MOTIF_CHOICES, verbose_name="Motif")
    description = models.TextField(blank=True, verbose_name="Description")

    date_souhaitee = models.DateField(verbose_name="Date souhaitée")
    heure_souhaitee = models.TimeField(verbose_name="Heure souhaitée")
    date_confirmee = models.DateTimeField(null=True, blank=True, verbose_name="Date confirmée")
    accepte_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rdv_acceptes",
        limit_choices_to={"role": User.Role.SECRETARY},
        verbose_name="Accepté par",
    )

    date_demande = models.DateTimeField(default=timezone.now)
    note_medecin = models.TextField(blank=True, verbose_name="Note du médecin")

    class Meta:
        verbose_name = "Rendez-vous"
        verbose_name_plural = "Rendez-vous"
        ordering = ["-date_demande"]

    def __str__(self):
        return f"RDV {self.patient.get_full_name()} — {self.date_souhaitee} ({self.statut})"

    def analyses_remplies(self):
        return self.resultats.exists()


class ResultatAnalyse(models.Model):
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="resultats",
        limit_choices_to={"role": User.Role.PATIENT},
    )
    rendez_vous = models.ForeignKey(
        RendezVous,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="resultats",
        verbose_name="Rendez-vous associé",
    )

    date_analyse = models.DateField(verbose_name="Date de l'analyse")
    date_soumission = models.DateTimeField(default=timezone.now)

    glycemie_a_jeun = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Glycémie à jeun (g/L)"
    )
    glycemie_post_prandiale = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Glycémie post-prandiale (g/L)",
    )
    hba1c = models.DecimalField(
        max_digits=4, decimal_places=2, null=True, blank=True, verbose_name="HbA1c (%)"
    )

    cholesterol_total = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Cholestérol total (g/L)"
    )
    hdl = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="HDL (g/L)")
    ldl = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="LDL (g/L)")
    triglycerides = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Triglycérides (g/L)"
    )

    creatinine = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True, verbose_name="Créatinine (mg/L)"
    )
    microalbuminurie = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True, verbose_name="Microalbuminurie (mg/24h)"
    )

    tension_systolique = models.IntegerField(null=True, blank=True, verbose_name="Tension systolique (mmHg)")
    tension_diastolique = models.IntegerField(null=True, blank=True, verbose_name="Tension diastolique (mmHg)")

    poids = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Poids (kg)")

    fichier_analyse = models.FileField(
        upload_to="analyses/", null=True, blank=True, verbose_name="Fichier (PDF, image)"
    )
    notes = models.TextField(blank=True, verbose_name="Notes complémentaires")

    lu_par_medecin = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Résultat d'analyse"
        verbose_name_plural = "Résultats d'analyses"
        ordering = ["-date_analyse"]

    def __str__(self):
        return f"Analyse {self.patient.get_full_name()} — {self.date_analyse}"


class Ordonnance(models.Model):
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="ordonnances",
        limit_choices_to={"role": User.Role.PATIENT},
    )
    medecin = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="ordonnances_redigees",
        limit_choices_to={"role": User.Role.DOCTOR},
        verbose_name="Médecin",
    )
    rendez_vous = models.ForeignKey(
        RendezVous, on_delete=models.SET_NULL, null=True, blank=True, related_name="ordonnances"
    )

    date_emission = models.DateField(default=timezone.now, verbose_name="Date d'émission")
    date_expiration = models.DateField(null=True, blank=True, verbose_name="Date d'expiration")

    contenu = models.TextField(verbose_name="Analyses et examens à réaliser")
    fichier_pdf = models.FileField(
        upload_to="ordonnances/", null=True, blank=True, verbose_name="Fichier PDF"
    )

    medicaments = models.TextField(blank=True, verbose_name="Médicaments prescrits")
    instructions = models.TextField(blank=True, verbose_name="Conseils")

    est_active = models.BooleanField(default=True, verbose_name="Active")
    date_creation = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Ordonnance"
        verbose_name_plural = "Ordonnances"
        ordering = ["-date_emission"]

    def __str__(self):
        return f"Ordonnance {self.patient.get_full_name()} — {self.date_emission}"

    def is_expiree(self):
        if self.date_expiration:
            return timezone.now().date() > self.date_expiration
        return False


class DemandeCNAM(models.Model):
    """Demande de prise en charge / feuille de soins CNAM."""

    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        ENVOYE = "envoye", "Envoyé au patient"

    class TypeSoins(models.TextChoices):
        CONSULTATION = "consultation", "Consultation"
        ANALYSES = "analyses", "Analyses biologiques"
        MEDICAMENTS = "medicaments", "Médicaments"
        HOSPITALISATION = "hospitalisation", "Hospitalisation"
        AUTRE = "autre", "Autre"

    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="demandes_cnam",
        limit_choices_to={"role": User.Role.PATIENT},
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_ATTENTE,
        verbose_name="Statut",
    )
    type_soins = models.CharField(
        max_length=30,
        choices=TypeSoins.choices,
        default=TypeSoins.CONSULTATION,
        verbose_name="Type de soins",
    )
    motif = models.TextField(verbose_name="Motif de la demande")
    num_carte_patient = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="N° carte CNAM (si connu)",
    )
    date_demande = models.DateTimeField(default=timezone.now)

    # Données remplies par la secrétaire
    num_assure = models.CharField(max_length=30, blank=True, verbose_name="N° assuré")
    num_carte_cnam = models.CharField(max_length=30, blank=True, verbose_name="N° carte CNAM")
    code_organisme = models.CharField(max_length=20, blank=True, verbose_name="Code organisme")
    medecin_prescripteur = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Médecin prescripteur",
    )
    diagnostic = models.CharField(max_length=255, blank=True, verbose_name="Diagnostic")
    actes_soins = models.TextField(blank=True, verbose_name="Actes / soins")
    date_soins = models.DateField(null=True, blank=True, verbose_name="Date des soins")
    montant_total = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name="Montant total (TND)",
    )
    taux_remboursement = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Taux de remboursement (%)",
    )
    observations = models.TextField(blank=True, verbose_name="Observations")
    traite_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cnam_traites",
        limit_choices_to={"role": User.Role.SECRETARY},
    )
    date_envoi = models.DateTimeField(null=True, blank=True, verbose_name="Date d'envoi")

    class Meta:
        verbose_name = "Demande CNAM"
        verbose_name_plural = "Demandes CNAM"
        ordering = ["-date_demande"]

    def __str__(self):
        return f"CNAM {self.patient.get_full_name()} — {self.get_statut_display()}"

    @property
    def peut_imprimer(self):
        return self.statut == self.Statut.ENVOYE


class Paiement(models.Model):
    """Paiement de la consultation, reçu par la secrétaire après délivrance de l'ordonnance."""

    TARIF_CONSULTATION_PAR_DEFAUT = 60

    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        DECLARE = "declare", "Déclaré par le patient"
        RECU = "recu", "Reçu par la secrétaire"
        ANNULE = "annule", "Annulé"

    class Methode(models.TextChoices):
        ESPECES = "especes", "Espèces"
        CARTE = "carte", "Carte bancaire"
        CHEQUE = "cheque", "Chèque"
        VIREMENT = "virement", "Virement bancaire"

    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="paiements",
        limit_choices_to={"role": User.Role.PATIENT},
    )
    ordonnance = models.OneToOneField(
        Ordonnance,
        on_delete=models.CASCADE,
        related_name="paiement",
        verbose_name="Ordonnance liée",
    )
    rendez_vous = models.ForeignKey(
        RendezVous,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="paiements",
        verbose_name="Rendez-vous",
    )

    montant = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=TARIF_CONSULTATION_PAR_DEFAUT,
        verbose_name="Montant (TND)",
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_ATTENTE,
    )
    methode = models.CharField(
        max_length=20,
        choices=Methode.choices,
        blank=True,
        verbose_name="Méthode de paiement",
    )

    note_patient = models.TextField(blank=True, verbose_name="Note du patient")
    reference = models.CharField(
        max_length=80,
        blank=True,
        verbose_name="Référence (n° chèque, transaction…)",
    )
    note_secretaire = models.TextField(blank=True, verbose_name="Note de la secrétaire")

    # Coordonnées bancaires (démo — en production passer par une passerelle PCI-DSS)
    carte_titulaire = models.CharField(
        max_length=120,
        blank=True,
        verbose_name="Titulaire de la carte",
    )
    carte_numero_masque = models.CharField(
        max_length=19,
        blank=True,
        verbose_name="Numéro de carte (masqué)",
        help_text="Seuls les 4 derniers chiffres sont conservés.",
    )
    carte_expiration = models.CharField(
        max_length=5,
        blank=True,
        verbose_name="Date d'expiration (MM/AA)",
    )

    date_creation = models.DateTimeField(default=timezone.now)
    date_declaration = models.DateTimeField(null=True, blank=True, verbose_name="Date déclaration patient")
    date_paiement = models.DateTimeField(null=True, blank=True, verbose_name="Date de paiement")
    recu_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="paiements_recus",
        limit_choices_to={"role": User.Role.SECRETARY},
        verbose_name="Reçu par",
    )

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ["-date_creation"]

    def __str__(self):
        return f"Paiement {self.patient.get_full_name()} — {self.montant} TND ({self.get_statut_display()})"

    @property
    def est_paye(self):
        return self.statut == self.Statut.RECU

    @property
    def est_en_attente_secretaire(self):
        return self.statut == self.Statut.DECLARE
