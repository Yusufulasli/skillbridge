"""Firm listing form. Field names are the ones core/templates/core/firma.html sends
(see docs/week2/sablon-context.md, section 5b): firm_name, field_of_study, type, working_hours,
experience_level, skills."""
from django import forms
from django.db import transaction

from .models import DataSource, Firm, Listing, Skill

REQUIRED = {"required": "Bu alan zorunlu."}
INVALID_CHOICE = {"required": "Bu alan zorunlu.", "invalid_choice": "Geçerli bir seçenek seçin."}


class ListingForm(forms.ModelForm):
    # Not a Listing field: the firm is created from this name when the form is saved.
    firm_name = forms.CharField(max_length=160, error_messages=REQUIRED)

    # Declared here (not in Meta.fields) so the form controls how the skills are saved.
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(),
        error_messages={
            "required": "En az bir beceri seçin.",
            "invalid_choice": "Geçersiz beceri.",
            "invalid_pk_value": "Geçersiz beceri.",
        },
    )

    class Meta:
        model = Listing
        fields = ["field_of_study", "type", "working_hours", "experience_level"]
        error_messages = {
            "field_of_study": INVALID_CHOICE,
            "type": INVALID_CHOICE,
            "experience_level": INVALID_CHOICE,
            "working_hours": {"max_length": "En fazla 60 karakter."},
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
