from django import forms
from .models import CulturalProfile, CulturalStory


class CulturalProfileForm(forms.ModelForm):
    class Meta:
        model = CulturalProfile
        fields = ["bio", "region", "language", "cultural_role", "joined_at"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
            "joined_at": forms.DateInput(attrs={"type": "date"}),
        }


class CulturalStoryForm(forms.ModelForm):
    class Meta:
        model = CulturalStory
        fields = ["title", "content", "category"]
        widgets = {
            "content": forms.Textarea(attrs={"rows": 6, "maxlength": 5000}),
        }