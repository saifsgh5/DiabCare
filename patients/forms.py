from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import User, RendezVous, ResultatAnalyse, Ordonnance, DemandeCNAM, Paiement


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"class": "form-control"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].widget.attrs.update({"class": "form-control"})


class PatientRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"class": "form-control"}))
    password2 = forms.CharField(
        label="Confirmation", widget=forms.PasswordInput(attrs={"class": "form-control"})
    )

    class Meta:
        model = User
        fields = [
            "email",
            "nom",
            "prenom",
            "telephone",
            "adresse",
            "date_naissance",
            "sexe",
            "type_diabete",
        ]
        widgets = {f: forms.TextInput(attrs={"class": "form-control"}) for f in ["nom", "prenom", "telephone"]}
        widgets.update(
            {
                "email": forms.EmailInput(attrs={"class": "form-control"}),
                "adresse": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
                "date_naissance": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
                "sexe": forms.Select(attrs={"class": "form-control"}),
                "type_diabete": forms.Select(attrs={"class": "form-control"}),
            }
        )

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PATIENT
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class SecretaryRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"class": "form-control"}))
    password2 = forms.CharField(
        label="Confirmation du mot de passe",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = User
        fields = ["email", "nom", "prenom", "telephone"]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "nom": forms.TextInput(attrs={"class": "form-control"}),
            "prenom": forms.TextInput(attrs={"class": "form-control"}),
            "telephone": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.SECRETARY
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class DoctorRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"class": "form-control"}))
    password2 = forms.CharField(
        label="Confirmation du mot de passe",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = User
        fields = ["email", "nom", "prenom", "telephone"]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "nom": forms.TextInput(attrs={"class": "form-control"}),
            "prenom": forms.TextInput(attrs={"class": "form-control"}),
            "telephone": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.DOCTOR
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            "email",
            "nom",
            "prenom",
            "telephone",
            "adresse",
            "date_naissance",
            "sexe",
            "type_diabete",
            "photo",
        ]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "nom": forms.TextInput(attrs={"class": "form-control"}),
            "prenom": forms.TextInput(attrs={"class": "form-control"}),
            "telephone": forms.TextInput(attrs={"class": "form-control"}),
            "adresse": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "date_naissance": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "sexe": forms.Select(attrs={"class": "form-control"}),
            "type_diabete": forms.Select(attrs={"class": "form-control"}),
            "photo": forms.FileInput(attrs={"class": "form-control"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Cet email est déjà utilisé.")
        return email


class RendezVousForm(forms.ModelForm):
    class Meta:
        model = RendezVous
        fields = ["motif", "description", "date_souhaitee", "heure_souhaitee"]
        widgets = {
            "motif": forms.Select(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "date_souhaitee": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "heure_souhaitee": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
        }


class ResultatAnalyseForm(forms.ModelForm):
    class Meta:
        model = ResultatAnalyse
        exclude = [
            "patient",
            "rendez_vous",
            "date_soumission",
            "lu_par_medecin",
            "fichier_analyse",
        ]
        widgets = {
            "date_analyse": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name in ("notes", "date_analyse"):
                continue
            field.widget.attrs.setdefault("class", "form-control")


class OrdonnanceForm(forms.ModelForm):
    class Meta:
        model = Ordonnance
        fields = ["contenu", "medicaments", "instructions", "date_expiration"]
        widgets = {
            "contenu": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 6,
                    "placeholder": "Ex. : HbA1c, bilan lipidique, créatinine, microalbuminurie…",
                }
            ),
            "medicaments": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Un médicament par ligne (nom, posologie)",
                }
            ),
            "instructions": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Hygiène de vie, alimentation, activité physique…",
                }
            ),
            "date_expiration": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["contenu"].label = "Analyses et examens à réaliser"
        self.fields["medicaments"].label = "Médicaments prescrits"
        self.fields["instructions"].label = "Conseils"


class SecretaryRdvDecisionForm(forms.Form):
    date_confirmee = forms.DateTimeField(
        label="Date et heure confirmées du rendez-vous",
        widget=forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        required=True,
    )


class DemandeCNAMPatientForm(forms.ModelForm):
    class Meta:
        model = DemandeCNAM
        fields = ["type_soins", "motif", "num_carte_patient"]
        widgets = {
            "type_soins": forms.Select(attrs={"class": "form-control"}),
            "motif": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Décrivez brièvement votre demande (consultation, analyses, etc.)",
                }
            ),
            "num_carte_patient": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ex. 1234567890"}
            ),
        }


import re


class PaiementPatientForm(forms.ModelForm):
    """Paiement par carte bancaire — le patient saisit ses coordonnées."""

    carte_titulaire = forms.CharField(
        label="Titulaire de la carte",
        max_length=120,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Nom et prénom tels qu'écrits sur la carte",
                "autocomplete": "cc-name",
            }
        ),
    )
    carte_numero = forms.CharField(
        label="Numéro de carte",
        max_length=23,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "1234 5678 9012 3456",
                "inputmode": "numeric",
                "autocomplete": "cc-number",
                "pattern": r"[0-9 ]{13,23}",
            }
        ),
    )
    carte_expiration = forms.CharField(
        label="Date d'expiration (MM/AA)",
        max_length=5,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "MM/AA",
                "autocomplete": "cc-exp",
                "pattern": r"\d{2}/\d{2}",
                "maxlength": "5",
            }
        ),
    )
    carte_cvv = forms.CharField(
        label="CVV",
        max_length=4,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "123",
                "inputmode": "numeric",
                "autocomplete": "cc-csc",
                "pattern": r"\d{3,4}",
                "maxlength": "4",
            }
        ),
        help_text="3 chiffres au dos de la carte. La valeur n'est pas conservée.",
    )

    class Meta:
        model = Paiement
        fields = ["note_patient"]
        widgets = {
            "note_patient": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Message optionnel à la secrétaire",
                }
            ),
        }

    def clean_carte_numero(self):
        raw = self.cleaned_data["carte_numero"]
        digits = re.sub(r"\D", "", raw)
        if not (13 <= len(digits) <= 19):
            raise forms.ValidationError("Numéro de carte invalide (13 à 19 chiffres).")
        if not self._luhn_check(digits):
            raise forms.ValidationError("Numéro de carte invalide.")
        self.cleaned_data["_carte_digits"] = digits
        return digits

    def clean_carte_expiration(self):
        value = (self.cleaned_data.get("carte_expiration") or "").strip()
        if not re.fullmatch(r"\d{2}/\d{2}", value):
            raise forms.ValidationError("Format attendu : MM/AA (par exemple 09/27).")
        mm = int(value[:2])
        if not 1 <= mm <= 12:
            raise forms.ValidationError("Mois invalide.")
        return value

    def clean_carte_cvv(self):
        cvv = (self.cleaned_data.get("carte_cvv") or "").strip()
        if not re.fullmatch(r"\d{3,4}", cvv):
            raise forms.ValidationError("CVV invalide (3 ou 4 chiffres).")
        return cvv

    @staticmethod
    def _luhn_check(digits: str) -> bool:
        total = 0
        for i, ch in enumerate(reversed(digits)):
            n = int(ch)
            if i % 2 == 1:
                n *= 2
                if n > 9:
                    n -= 9
            total += n
        return total % 10 == 0

    def save(self, commit=True):
        paiement = super().save(commit=False)
        digits = self.cleaned_data.get("_carte_digits", "")
        paiement.carte_titulaire = self.cleaned_data["carte_titulaire"]
        paiement.carte_numero_masque = (
            f"**** **** **** {digits[-4:]}" if digits else ""
        )
        paiement.carte_expiration = self.cleaned_data["carte_expiration"]
        paiement.methode = Paiement.Methode.CARTE
        if commit:
            paiement.save()
        return paiement


class PaiementSecretaireForm(forms.ModelForm):
    """La secrétaire enregistre le paiement reçu."""

    class Meta:
        model = Paiement
        fields = ["montant", "methode", "reference", "note_secretaire"]
        widgets = {
            "montant": forms.NumberInput(attrs={"class": "form-control", "step": "0.001"}),
            "methode": forms.Select(attrs={"class": "form-control"}),
            "reference": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "N° de chèque, ID transaction, etc.",
                }
            ),
            "note_secretaire": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["methode"].required = True


class DemandeCNAMSecretaryForm(forms.ModelForm):
    class Meta:
        model = DemandeCNAM
        fields = [
            "num_assure",
            "num_carte_cnam",
            "code_organisme",
            "medecin_prescripteur",
            "diagnostic",
            "actes_soins",
            "date_soins",
            "montant_total",
            "taux_remboursement",
            "observations",
        ]
        widgets = {
            "num_assure": forms.TextInput(attrs={"class": "form-control"}),
            "num_carte_cnam": forms.TextInput(attrs={"class": "form-control"}),
            "code_organisme": forms.TextInput(attrs={"class": "form-control"}),
            "medecin_prescripteur": forms.TextInput(attrs={"class": "form-control"}),
            "diagnostic": forms.TextInput(attrs={"class": "form-control"}),
            "actes_soins": forms.Textarea(attrs={"class": "form-control", "rows": 5}),
            "date_soins": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "montant_total": forms.NumberInput(attrs={"class": "form-control", "step": "0.001"}),
            "taux_remboursement": forms.NumberInput(
                attrs={"class": "form-control", "min": 0, "max": 100}
            ),
            "observations": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
