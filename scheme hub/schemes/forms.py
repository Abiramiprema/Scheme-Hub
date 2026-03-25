from __future__ import annotations

from decimal import Decimal

from django import forms

from .eligibility import Applicant


class ApplicantForm(forms.Form):
    name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={"placeholder": "Your full name"}))
    age = forms.IntegerField(min_value=0, max_value=120)
    gender = forms.ChoiceField(
        choices=[
            ("female", "Female"),
            ("male", "Male"),
            ("other", "Other"),
        ]
    )
    state = forms.CharField(max_length=80, help_text="Example: Tamil Nadu")
    category = forms.ChoiceField(
        choices=[
            ("general", "General"),
            ("obc", "OBC"),
            ("sc", "SC"),
            ("st", "ST"),
            ("ews", "EWS"),
        ]
    )
    family_income = forms.DecimalField(min_value=Decimal("0"), max_digits=12, decimal_places=2)
    occupation = forms.ChoiceField(
        choices=[
            ("student", "Student"),
            ("farmer", "Farmer"),
            ("salaried", "Salaried"),
            ("self_employed", "Self-employed"),
            ("homemaker", "Homemaker"),
            ("other", "Other"),
        ]
    )
    employment_status = forms.ChoiceField(
        choices=[
            ("unemployed", "Unemployed"),
            ("employed", "Employed"),
            ("self_employed", "Self-employed"),
            ("student", "Student"),
        ]
    )
    is_student = forms.BooleanField(required=False, initial=False)
    education_level = forms.ChoiceField(
        choices=[
            ("school", "School/12th"),
            ("diploma", "Diploma/ITI"),
            ("graduate", "Graduate"),
            ("postgraduate", "Postgraduate"),
            ("other", "Other"),
        ],
        initial="other",
    )
    has_disability = forms.BooleanField(required=False, initial=False)
    residence = forms.ChoiceField(
        choices=[
            ("rural", "Rural"),
            ("urban", "Urban"),
            ("unknown", "Prefer not to say"),
        ],
        initial="unknown",
    )
    land_holding_acres = forms.DecimalField(
        required=False,
        min_value=Decimal("0"),
        max_digits=8,
        decimal_places=2,
        help_text="Only needed for farmer-related schemes.",
    )

    def to_applicant(self) -> Applicant:
        if not self.is_valid():
            raise ValueError("Form must be valid to build Applicant.")
        cd = self.cleaned_data
        land = cd.get("land_holding_acres")
        return Applicant(
            name=cd["name"],
            age=cd["age"],
            gender=cd["gender"],
            state=cd["state"],
            category=cd["category"],
            family_income=cd["family_income"],
            occupation=cd["occupation"],
            employment_status=cd["employment_status"],
            is_student=cd.get("is_student", False) or cd.get("occupation") == "student",
            education_level=cd.get("education_level", "other"),
            has_disability=bool(cd.get("has_disability", False)),
            residence=cd.get("residence", "unknown"),
            land_holding_acres=land if land not in ("", None) else None,
        )

