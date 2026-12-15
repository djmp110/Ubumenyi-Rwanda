from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .forms import CulturalProfileForm, CulturalStoryForm
from .models import CulturalProfile, CulturalStory


# ---------- HOME & MEMBERS ----------
def home(request):
    return render(request, "culture/home.html")


def member_list(request):
    members = User.objects.select_related("cultural_profile").all()
    return render(request, "culture/member_list.html", {"members": members})


# ---------- CULTURAL PROFILE (OneToOne) ----------
def profile_create(request, user_id):
    user = get_object_or_404(User, pk=user_id)

    if getattr(user, "cultural_profile", None):
        return redirect("profile_detail", pk=user.cultural_profile.pk)

    if request.method == "POST":
        form = CulturalProfileForm(request.POST)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = user
            profile.save()
            return redirect("profile_detail", pk=profile.pk)
    else:
        form = CulturalProfileForm()

    context = {"form": form, "action": "Create", "owner": user}
    return render(request, "culture/profile_form.html", context)


def profile_detail(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)
    return render(request, "culture/profile_detail.html", {"profile": profile})


def profile_update(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)
    if request.method == "POST":
        form = CulturalProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("profile_detail", pk=profile.pk)
    else:
        form = CulturalProfileForm(instance=profile)

    context = {"form": form, "action": "Update", "owner": profile.user}
    return render(request, "culture/profile_form.html", context)


def profile_delete(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)
    if request.method == "POST":
        profile.delete()
        return redirect("member_list")
    return render(request, "culture/profile_delete.html", {"profile": profile})


# ---------- CULTURAL STORIES (ForeignKey) ----------
def story_list(request):
    stories = CulturalStory.objects.select_related("user").all()
    return render(request, "culture/story_list.html", {"stories": stories})


def story_detail(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)
    return render(request, "culture/story_detail.html", {"story": story})


def member_stories(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    stories = user.cultural_stories.all()
    return render(request, "culture/member_stories.html",
                  {"user": user, "stories": stories})


def story_create(request, user_id):
    user = get_object_or_404(User, pk=user_id)

    if request.method == "POST":
        form = CulturalStoryForm(request.POST)
        if form.is_valid():
            story = form.save(commit=False)
            story.user = user
            story.save()
            messages.success(request, f"Story “{story.title}” was published.")
            return redirect("story_detail", pk=story.pk)
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalStoryForm()

    context = {
        "form": form,
        "action": "Create",
        "owner": user,
    }
    return render(request, "culture/story_form.html", context)


def story_update(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)
    if request.method == "POST":
        form = CulturalStoryForm(request.POST, instance=story)
        if form.is_valid():
            form.save()
            return redirect("story_detail", pk=story.pk)
    else:
        form = CulturalStoryForm(instance=story)

    context = {"form": form, "action": "Update", "owner": story.user}
    return render(request, "culture/story_form.html", context)


def story_delete(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)
    if request.method == "POST":
        story.delete()
        messages.info(request, f"Story “{story.title}” was deleted.")
        return redirect("story_list")
    return render(request, "culture/story_delete.html", {"story": story})



@login_required
def my_story_create(request):
    if request.method == "POST":
        form = CulturalStoryForm(request.POST)
        if form.is_valid():
            story = form.save(commit=False)
            story.user = request.user
            story.save()
            messages.success(request, f"Story “{story.title}” was published.")
            return redirect("story_detail", pk=story.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalStoryForm()

    return render(request, "culture/story_form.html", {
        "form": form,
        "action": "Create",
        "owner": request.user,
    })