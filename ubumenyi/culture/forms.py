from datetime import timedelta

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from security.uploads import clean_photo, validate_video

from .models import CulturalProfile, CulturalStory, Event, Tag

MAX_TAGS = 8


class CulturalProfileForm(forms.ModelForm):
    class Meta:
        model = CulturalProfile
        fields = [
            "bio", "country", "region", "language", "cultural_role",
            "joined_at", "profile_picture",
        ]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
            "joined_at": forms.DateInput(attrs={"type": "date"}),
            "profile_picture": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }
        labels = {
            "region": "District or region",
            "language": "Languages you speak",
            "cultural_role": "Your cultural role",
            "joined_at": "Practising since",
        }

    def clean_profile_picture(self):
        return clean_photo(self.cleaned_data.get("profile_picture"))


class CulturalStoryForm(forms.ModelForm):
    tags = forms.CharField(
        required=False,
        max_length=300,
        help_text="Separate tags with commas, for example: drums, wedding, wisdom",
    )

    class Meta:
        model = CulturalStory
        fields = ["title", "content", "category", "country", "image", "video"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. The proverb of the tortoise"}),
            "content": forms.Textarea(attrs={
                "rows": 10,
                "placeholder": "Write the story, proverb, song, craft, history or language note",
            }),
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "video": forms.ClearableFileInput(attrs={"accept": "video/*"}),
        }
        labels = {
            "title": "Story title",
            "content": "Story content",
            "category": "Cultural category",
            "image": "Cover image (optional)",
            "video": "Short video (optional)",
        }

    field_order = ["title", "content", "category", "country", "tags", "image", "video"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["tags"] = ", ".join(tag.name for tag in self.instance.tags.all())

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

    def clean_image(self):
        return clean_photo(self.cleaned_data.get("image"))

    def clean_video(self):
        file = self.cleaned_data.get("video")
        validate_video(file)
        return file

    def clean_tags(self):
        names = {}
        for part in self.cleaned_data["tags"].split(","):
            name = " ".join(part.split()).lower()[:40]
            slug = slugify(name, allow_unicode=True)
            if slug:
                names.setdefault(slug, name)
        if len(names) > MAX_TAGS:
            raise forms.ValidationError(f"Use at most {MAX_TAGS} tags.")
        return names

    def _save_m2m(self):
        super()._save_m2m()
        tags = []
        for slug, name in self.cleaned_data["tags"].items():
            tag = Tag.objects.filter(Q(slug=slug) | Q(name__iexact=name)).first()
            tags.append(tag or Tag.objects.create(slug=slug, name=name))
        self.instance.tags.set(tags)


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "location", "country", "starts_at", "picture"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "starts_at": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }
        labels = {"title": "Event name", "location": "Place", "starts_at": "Date and time",
                  "picture": "Picture (optional)"}

    def clean_picture(self):
        return clean_photo(self.cleaned_data.get("picture"))

    def clean_starts_at(self):
        starts_at = self.cleaned_data["starts_at"]
        if starts_at < timezone.now() - timedelta(minutes=5):
            raise forms.ValidationError("Choose a date and time that has not passed yet.")
        return starts_at


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Used if you forget your password.")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user
