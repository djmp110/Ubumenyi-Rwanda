"""Recording how each Kinyarwanda word is said.

Kinyarwanda uses tones that spelling does not show, and computer voices often get them
wrong. So the sounds are recorded by a person who speaks the language, one for each word
and meaning.
"""
from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.csp import CSP
from django.views.decorators.csp import csp_override

from learn.models import Phrase
from security import audit

from .access import staff_page
from .forms import SoundForm

# The recording page plays back what was just recorded, before it is sent.
RECORDING_CSP = {**settings.SECURE_CSP, "media-src": [CSP.SELF, "blob:"]}
# Only this page may ask for the microphone. Everywhere else it stays switched off.
RECORDING_PERMISSIONS = "camera=(), microphone=(self), geolocation=(), payment=()"


def _recordable(user):
    """The words this person may record. As with editing, a teacher may only change
    their own chapters before they are published."""
    words = Phrase.objects.select_related("lesson__course")
    if not user.has_perm("learn.publish_lesson"):
        words = words.filter(lesson__author=user).exclude(lesson__status="published")
    return words.order_by(
        "lesson__course__order", "lesson__course_id", "lesson__order", "lesson_id",
        "order", "pk")


def _next_missing(words, after):
    """The next word without a sound after this one, or else the first such word."""
    ids = list(words.values_list("pk", flat=True))
    missing = set(words.filter(audio="").values_list("pk", flat=True)) - {after}
    start = ids.index(after) + 1 if after in ids else 0
    return next((pk for pk in ids[start:] + ids[:start] if pk in missing), None)


def _same_word(words, word, old_name):
    """The same word with the same meaning, without its own different sound."""
    without = Q(audio="")
    if old_name:
        without |= Q(audio=old_name)
    return words.filter(
        without, kinyarwanda__iexact=word.kinyarwanda, english__iexact=word.english)


@staff_page("learn.change_lesson")
def sounds(request):
    words = _recordable(request.user)
    total = words.count()
    missing = words.filter(audio="")
    show = "all" if request.GET.get("show") == "all" else "missing"
    query = request.GET.get("q", "").strip()
    listed = words if show == "all" else missing
    if query:
        listed = listed.filter(Q(kinyarwanda__icontains=query) | Q(english__icontains=query))
    return render(request, "portal/manage/sounds.html", {
        "page": Paginator(listed, 30).get_page(request.GET.get("page")),
        "total": total, "recorded": total - missing.count(),
        "first": missing.first(), "show": show, "q": query,
    })


@staff_page("learn.change_lesson")
@csp_override(RECORDING_CSP)
def sound_record(request, pk):
    words = _recordable(request.user)
    word = get_object_or_404(words, pk=pk)
    remove = request.method == "POST" and "remove" in request.POST
    sending = request.method == "POST" and not remove
    form = SoundForm(request.POST if sending else None, request.FILES if sending else None)
    name = f"{word.kinyarwanda} ({word.english})"

    if remove and word.audio:
        old = word.audio.name
        _same_word(words, word, old).filter(audio=old).update(audio="")
        audit.log(request, "word_sound_removed", name)
        messages.success(request, "The sound is removed.")
        return redirect("manage_sound_record", pk=word.pk)

    if sending and form.is_valid():
        old = word.audio.name
        word.audio = form.cleaned_data["audio"]
        word.save(update_fields=["audio"])
        _same_word(words, word, old).update(audio=word.audio.name)
        audit.log(request, "word_recorded", name)
        messages.success(request, f"Saved the sound of \u201c{word.kinyarwanda}\u201d.")
        following = _next_missing(words, word.pk)
        if following:
            return redirect("manage_sound_record", pk=following)
        return redirect("manage_sounds")

    others = sorted(set(
        Phrase.objects.filter(kinyarwanda__iexact=word.kinyarwanda)
        .exclude(english__iexact=word.english).values_list("english", flat=True)))
    response = render(request, "portal/manage/sound_record.html", {
        "word": word, "form": form, "others": others,
        "next_pk": _next_missing(words, word.pk),
    })
    response["Permissions-Policy"] = RECORDING_PERMISSIONS
    return response
