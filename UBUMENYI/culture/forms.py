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
            "title": forms.TextInput(attrs={
                "placeholder": "e.g. The proverb of the tortoise",
                "maxlength": 200,
            }),
            "content": forms.Textarea(attrs={
                "rows": 8,
                "maxlength": 5000,
                "placeholder": "Write the story, proverb, song, craft, history or language note…",
            }),
            "category": forms.Select(),
        }
        labels = {
            "title": "Story title",
            "content": "Story content",
            "category": "Cultural category",
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError("Title must be at least 3 characters.")
        return title

    def clean_content(self):
        content = self.cleaned_data["content"].strip()
        if len(content) < 20:
            raise forms.ValidationError("Content must be at least 20 characters.")
        return content