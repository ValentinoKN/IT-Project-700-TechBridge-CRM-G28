from django import forms
from django.db.models.functions import Lower, Trim
from .models import Activity, Company, Contact, Deal, FollowUp, Lead


class BootstrapForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            # This adds the same Bootstrap look without styling every HTML input by hand.
            field.widget.attrs["class"] = "form-control"


class CompanyForm(BootstrapForm):
    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        existing = Company.objects.annotate(normal_name=Lower(Trim("name"))).filter(normal_name=name.lower())
        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise forms.ValidationError("A company with this name already exists.")
        return name

    class Meta:
        model = Company
        fields = ["name", "industry", "phone", "email", "account_manager"]


class ContactForm(BootstrapForm):
    class Meta:
        model = Contact
        fields = ["company", "first_name", "last_name", "email", "phone", "assigned_to"]


class LeadForm(BootstrapForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Conversion creates the deal. A normal edit must not skip that step.
        if self.instance.pk and self.instance.status == "Converted":
            self.fields["status"].disabled = True
        else:
            self.fields["status"].choices = [choice for choice in Lead.STATUS_CHOICES if choice[0] != "Converted"]

    def clean_contact(self):
        contact = self.cleaned_data["contact"]
        if (self.instance.pk and contact.pk != self.instance.contact_id
                and self.instance.follow_ups.exists()):
            raise forms.ValidationError(
                "This lead has follow-ups. Keep the original contact to preserve their history."
            )
        return contact

    class Meta:
        model = Lead
        fields = ["contact", "source", "status", "assigned_to", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class DealForm(BootstrapForm):
    class Meta:
        model = Deal
        fields = ["contact", "title", "stage", "value", "expected_close_date", "owner"]
        widgets = {"expected_close_date": forms.DateInput(attrs={"type": "date"})}


class ActivityForm(BootstrapForm):
    class Meta:
        model = Activity
        fields = ["contact", "deal", "activity_type", "detail", "owner"]
        widgets = {"detail": forms.Textarea(attrs={"rows": 3})}


def open_leads(contact_id, user):
    leads = Lead.objects.filter(contact_id=contact_id).exclude(status__in=["Converted", "Lost"])
    if not user.can_manage_all:
        leads = leads.filter(assigned_to=user)
    return leads.select_related("contact").order_by("pk")


def lead_label(lead):
    return f"{lead.contact} - {lead.source} ({lead.status})"


class FollowUpForm(BootstrapForm):
    class Meta:
        model = FollowUp
        fields = ["contact", "lead", "follow_up_type", "scheduled_for", "notes", "status", "assigned_to"]
        widgets = {
            "scheduled_for": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {"scheduled_for": "Use South African local time."}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scheduled_for"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["lead"].label_from_instance = lead_label
        raw_contact = self.data.get("contact") if self.is_bound else self.initial.get("contact")
        try:
            contact = self.fields["contact"].to_python(getattr(raw_contact, "pk", raw_contact))
        except (forms.ValidationError, OverflowError):
            contact = None
        leads = Lead.objects.none()
        if contact:
            if user.can_manage_all or contact.assigned_to_id == user.pk:
                leads = open_leads(contact.pk, user)
            # An existing task must remain editable after conversion or reassignment.
            if self.instance.lead_id and contact.pk == self.instance.contact_id:
                leads = leads | Lead.objects.filter(pk=self.instance.lead_id, contact=contact)
        self.fields["lead"].queryset = leads.select_related("contact").order_by("pk")
