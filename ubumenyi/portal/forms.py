from datetime import timedelta

from django import forms
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from django.utils.text import slugify

from culture.forms import EventForm
from culture.models import Country, MediaItem, Proverb
from learn.models import AUDIO_TYPES, Lesson, LiveSession, Phrase, Question
from security.uploads import clean_photo, validate_audio, validate_picture

from .models import Suggestion


class PhotoFields:
    """Check new photos and remove the hidden details in them."""

    photo_fields = ()

    def clean(self):
        data = super().clean()
        for name in self.photo_fields:
            file = data.get(name)
            if file and not getattr(file, "_committed", False):
                data[name] = clean_photo(file)
        return data


class ChapterForm(PhotoFields, forms.ModelForm):
    photo_fields = ("picture",)

    class Meta:
        model = Lesson
        fields = ["course", "title", "order", "intro", "body", "title_rw", "body_rw", "tip",
                  "country", "picture", "video", "audio", "book", "sources"]
        labels = {"intro": "Short introduction", "body": "Text in English",
                  "body_rw": "Text in Kinyarwanda", "tip": "A culture note",
                  "country": "Country (if it is about one)", "video": "Video",
                  "audio": "Sound", "book": "Book (PDF)", "order": "Place in the course"}
        widgets = {name: forms.Textarea(attrs={"rows": rows}) for name, rows in (
            ("intro", 3), ("body", 10), ("body_rw", 10), ("tip", 3), ("sources", 3))}

    def save(self, commit=True):
        lesson = super().save(commit=False)
        if not lesson.slug:
            base = slugify(lesson.title)[:90] or "chapter"
            slug, number = base, 1
            while Lesson.objects.filter(course=lesson.course, slug=slug).exists():
                number += 1
                slug = f"{base}-{number}"
            lesson.slug = slug
        if commit:
            lesson.save()
        return lesson


QuestionFormSet = forms.inlineformset_factory(
    Lesson, Question, extra=2, can_delete=True,
    fields=["prompt", "correct_answer", "wrong_answer_1", "wrong_answer_2", "wrong_answer_3"],
    labels={"prompt": "Question", "correct_answer": "Right answer",
            "wrong_answer_1": "Wrong answer 1", "wrong_answer_2": "Wrong answer 2",
            "wrong_answer_3": "Wrong answer 3"},
)


PhraseFormSet = forms.inlineformset_factory(
    Lesson, Phrase, extra=3, can_delete=True,
    fields=["kinyarwanda", "english", "instead_of", "note", "audio"],
    labels={"instead_of": "Do not say (only for Ikeshamvugo)",
            "note": "Note (how or when it is used)", "audio": "Recording of the word"},
)


class SoundForm(forms.Form):
    """The recording of one word."""

    audio = forms.FileField(
        label="Or choose a sound file (MP3, OGG, WAV or M4A)",
        validators=[FileExtensionValidator(AUDIO_TYPES), validate_audio],
        error_messages={"required": "Record the word or choose a file first."},
        widget=forms.FileInput(attrs={"accept": ".mp3,.ogg,.wav,.m4a,audio/*"}))


class ProverbForm(forms.ModelForm):
    class Meta:
        model = Proverb
        fields = ["text", "translation", "meaning", "language"]
        labels = {"text": "Proverb", "translation": "In English", "meaning": "What it teaches"}
        widgets = {"meaning": forms.Textarea(attrs={"rows": 4})}


class MediaForm(forms.ModelForm):
    class Meta:
        model = MediaItem
        fields = ["kind", "title", "description", "country", "pillar", "file", "cover",
                  "credit"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def clean(self):
        data = super().clean()
        for name, is_photo in (("file", data.get("kind") == "picture"), ("cover", True)):
            file = data.get(name)
            if is_photo and file and not getattr(file, "_committed", False):
                try:
                    validate_picture(file)  # refuse first, then remove hidden details
                except forms.ValidationError as error:
                    self.add_error(name, error)
                    continue
                data[name] = clean_photo(file)
        return data


class AgentPictureForm(forms.ModelForm):
    """One picture for the library. An admin publishes it or sends it back."""

    class Meta:
        model = MediaItem
        fields = ["title", "description", "country", "file", "credit"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4}),
                   "file": forms.FileInput(attrs={"accept": "image/*"})}
        labels = {"file": "Picture"}
        help_texts = {"file": "JPG, PNG or WebP, up to 10 MB."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.kind = "picture"

    def clean_file(self):
        file = self.cleaned_data.get("file")
        validate_picture(file)  # refuse first, then remove hidden details
        return clean_photo(file)


class SuggestionForm(forms.ModelForm):
    class Meta:
        model = Suggestion
        fields = ["text"]
        labels = {"text": "Your suggestion"}
        widgets = {"text": forms.Textarea(attrs={"rows": 4})}


def _date_time():
    return forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")


class SessionForm(forms.ModelForm):
    class Meta:
        model = LiveSession
        fields = ["title", "description", "pillar", "starts_at", "duration_minutes",
                  "location", "join_url"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4}), "starts_at": _date_time()}
        labels = {"starts_at": "Date and time", "duration_minutes": "Length in minutes",
                  "location": "Place (if people meet)"}

    def clean_starts_at(self):
        starts_at = self.cleaned_data["starts_at"]
        if "starts_at" in self.changed_data and starts_at < timezone.now() - timedelta(minutes=5):
            raise forms.ValidationError("Choose a date and time that has not passed yet.")
        return starts_at


class StaffEventForm(EventForm):
    class Meta(EventForm.Meta):
        widgets = {"description": forms.Textarea(attrs={"rows": 5}), "starts_at": _date_time()}


class CountryForm(PhotoFields, forms.ModelForm):
    photo_fields = ("picture",)

    class Meta:
        model = Country
        fields = ["summary", "culture", "capital", "languages", "picture"]
        widgets = {"culture": forms.Textarea(attrs={"rows": 10})}


class NewCountryForm(CountryForm):
    class Meta(CountryForm.Meta):
        fields = ["name", "region"] + CountryForm.Meta.fields

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        self.instance.slug = slugify(name)
        if not self.instance.slug or Country.objects.filter(slug=self.instance.slug).exists():
            raise forms.ValidationError("This country is already there, or the name is empty.")
        return name
