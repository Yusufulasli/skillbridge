"""Firm listing form. Field names are the ones core/templates/core/firma.html sends
(see docs/week2/sablon-context.md, section 5b): firm_name, field_of_study, type, working_hours,
experience_level, skills."""
from django import forms
from django.db import transaction

from .models import DataSource, Firm, Listing, Skill

# Error messages say which field is wrong and what to do, so the firm can fix the form
# (core/templates/core/firma.html shows them next to each field and in a list at the top).


class ListingForm(forms.ModelForm):
    # Not a Listing field: the firm is created from this name when the form is saved.
    # Spaces are stripped first, so a name made only of spaces counts as empty.
    firm_name = forms.CharField(
        max_length=160,
        error_messages={
            "required": "Firma adını yazın.",
            "max_length": "Firma adı en fazla %(limit_value)d karakter olabilir (şu an %(show_value)d karakter).",
        },
    )

    # Declared here (not in Meta.fields) so the form controls how the skills are saved.
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(),
        error_messages={
            "required": "En az bir gerekli beceri seçin.",
            "invalid_choice": "Seçilen beceri listede yok. Sayfayı yenileyip listeden tekrar seçin.",
            "invalid_pk_value": "Seçilen beceri listede yok. Sayfayı yenileyip listeden tekrar seçin.",
        },
    )

    class Meta:
        model = Listing
        fields = ["field_of_study", "type", "working_hours", "experience_level"]
        error_messages = {
            "field_of_study": {
                "required": "Bir alan / bölüm seçin.",
                "invalid_choice": "Listeden bir alan / bölüm seçin.",
            },
            "type": {
                "required": "İlan türünü seçin (staj, iş veya firma ziyareti).",
                "invalid_choice": "İlan türünü listeden seçin.",
            },
            "experience_level": {
                "required": "Beklenen deneyim düzeyini seçin.",
                "invalid_choice": "Deneyim düzeyini listeden seçin.",
            },
            "working_hours": {
                "max_length": "Çalışma saatleri en fazla %(limit_value)d karakter olabilir "
                "(şu an %(show_value)d karakter). Kısaca yazın, ör. \"Hafta içi 08:00–17:00\".",
            },
        }

    @transaction.atomic
    def save(self, commit=True):
        """Create a NEW firm (publish_consent=False) and its listing, as real data.

        A new firm is created on every submission, even if the name matches an existing approved firm.
        Otherwise anyone could type an approved firm's name and publish a listing without review.
        The admin approves by ticking the firm's publish_consent (or by moving the listing to the existing firm).
        """
        if not commit:
            raise ValueError("ListingForm creates a firm and skill links; call save() with commit=True.")
        firm = Firm.objects.create(
            name=self.cleaned_data["firm_name"],
            data_source=DataSource.REAL,
            publish_consent=False,
        )
        listing = super().save(commit=False)
        listing.firm = firm
        listing.data_source = DataSource.REAL
        listing.is_active = True
        # The form has no title field; build a readable one, e.g. "Staj - Talaşlı imalat".
        listing.title = f"{listing.get_type_display()} - {listing.get_field_of_study_display()}"
        listing.save()
        listing.skills.set(self.cleaned_data["skills"])
        return listing
