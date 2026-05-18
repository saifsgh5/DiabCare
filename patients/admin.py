from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm

from .models import User, RendezVous, ResultatAnalyse, Ordonnance, DemandeCNAM, Paiement


class StaffUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


class StaffUserAddForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmation", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("email", "nom", "prenom", "telephone", "role")

    def clean_password2(self):
        if self.cleaned_data.get("password1") != self.cleaned_data.get("password2"):
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return self.cleaned_data["password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = StaffUserChangeForm
    add_form = StaffUserAddForm
    list_display = ("email", "prenom", "nom", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("email", "nom", "prenom")
    ordering = ("email",)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Profil",
            {
                "fields": (
                    "nom",
                    "prenom",
                    "telephone",
                    "role",
                    "adresse",
                    "date_naissance",
                    "sexe",
                    "type_diabete",
                    "photo",
                )
            },
        ),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "nom", "prenom", "telephone", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(RendezVous)
class RendezVousAdmin(admin.ModelAdmin):
    list_display = ("patient", "statut", "motif", "date_souhaitee", "date_demande")
    list_filter = ("statut", "motif")
    search_fields = ("patient__email", "patient__nom", "patient__prenom", "motif")


@admin.register(ResultatAnalyse)
class ResultatAnalyseAdmin(admin.ModelAdmin):
    list_display = ("patient", "rendez_vous", "date_analyse", "lu_par_medecin")
    list_filter = ("lu_par_medecin",)


@admin.register(Ordonnance)
class OrdonnanceAdmin(admin.ModelAdmin):
    list_display = ("patient", "medecin", "date_emission", "est_active")
    list_filter = ("est_active",)
    search_fields = ("patient__email", "patient__nom", "patient__prenom")


@admin.register(DemandeCNAM)
class DemandeCNAMAdmin(admin.ModelAdmin):
    list_display = ("patient", "statut", "type_soins", "date_demande", "date_envoi")
    list_filter = ("statut", "type_soins")
    search_fields = ("patient__email", "patient__nom", "patient__prenom", "num_carte_cnam")


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = ("patient", "montant", "statut", "methode", "date_paiement", "recu_par")
    list_filter = ("statut", "methode")
    search_fields = ("patient__email", "patient__nom", "patient__prenom", "reference")
    autocomplete_fields = ("patient", "ordonnance", "rendez_vous", "recu_par")
