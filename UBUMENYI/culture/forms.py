from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import CulturalProfile, CulturalStory


MAX_IMAGE_MB = 10
MAX_VIDEO_MB = 100


def validate_image_size(file):
    if file and file.size > MAX_IMAGE_MB * 1024 * 1024:
        raise forms.ValidationError(f"Image must be under {MAX_IMAGE_MB} MB.")


def validate_video_size(file):
    if file and file.size > MAX_VIDEO_MB * 1024 * 1024:
        raise forms.ValidationError(f"Video must be under {MAX_VIDEO_MB} MB.")


class CulturalProfileForm(forms.ModelForm):
    class Meta:
        model = CulturalProfile
        fields = ["bio", "region", "language", "cultural_role", "joined_at", "profile_picture"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
            "joined_at": forms.DateInput(attrs={"type": "date"}),
            "profile_picture": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_profile_picture(self):
        file = self.cleaned_data.get("profile_picture")
        validate_image_size(file)
        return file


class CulturalStoryForm(forms.ModelForm):
    class Meta:
        model = CulturalStory
        fields = ["title", "content", "category", "image", "video"]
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
        file = self.cleaned_data.get("image")
        validate_image_size(file)
        return file

    def clean_video(self):
        file = self.cleaned_data.get("video")
        validate_video_size(file)
        return file

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Required for password reset.")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)



class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Required for password reset.")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user