from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, get_object_or_404, redirect

from .forms import CulturalProfileForm, CulturalStoryForm, SignUpForm
from .models import CulturalProfile, CulturalStory



# Helpers

def is_owner_or_staff(user, obj):
    """True if the user owns obj (obj.user == user) or is staff/superuser."""
    return (
        user.is_authenticated
        and (obj.user == user or user.is_staff or user.is_superuser)
    )



# Home

def home(request):
    return render(request, "culture/home.html")



# Auth

def signup(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to Ubumenyi Culture, {user.username}!")
            return redirect("home")
        messages.error(request, "Please fix the errors below.")
    else:
        form = SignUpForm()

    return render(request, "culture/signup.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")



# Members

def member_list(request):
    members = User.objects.select_related("cultural_profile").all()
    return render(request, "culture/member_list.html", {"members": members})



# Cultural Profile (OneToOne with User)

@login_required
def profile_create(request, user_id):
    user_obj = get_object_or_404(User, pk=user_id)

    # Regular user can only create their own profile
    if not (request.user == user_obj or request.user.is_staff):
        messages.error(request, "You can only create your own profile.")
        return redirect("member_list")

    if getattr(user_obj, "cultural_profile", None):
        return redirect("profile_detail", pk=user_obj.cultural_profile.pk)

    if request.method == "POST":
        form = CulturalProfileForm(request.POST, request.FILES)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = user_obj
            profile.save()
            messages.success(request, "Cultural profile created.")
            return redirect("profile_detail", pk=profile.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalProfileForm()

    return render(request, "culture/profile_form.html", {
        "form": form, "action": "Create", "owner": user_obj,
    })


def profile_detail(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)
    return render(request, "culture/profile_detail.html", {"profile": profile})


@login_required
def profile_update(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)

    if not is_owner_or_staff(request.user, profile):
        messages.error(request, "You can only edit your own profile.")
        return redirect("profile_detail", pk=profile.pk)

    if request.method == "POST":
        form = CulturalProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile_detail", pk=profile.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalProfileForm(instance=profile)

    return render(request, "culture/profile_form.html", {
        "form": form, "action": "Update", "owner": profile.user,
    })


@login_required
def profile_delete(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)

    if not is_owner_or_staff(request.user, profile):
        messages.error(request, "You can only delete your own profile.")
        return redirect("profile_detail", pk=profile.pk)

    if request.method == "POST":
        profile.delete()
        messages.info(request, "Profile deleted.")
        return redirect("member_list")

    return render(request, "culture/profile_delete.html", {"profile": profile})



# Cultural Stories (ForeignKey to User)

def story_list(request):
    stories = CulturalStory.objects.select_related("user").all()
    return render(request, "culture/story_list.html", {"stories": stories})


def story_detail(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)
    return render(request, "culture/story_detail.html", {"story": story})


def member_stories(request, user_id):
    user_obj = get_object_or_404(User, pk=user_id)
    stories = user_obj.cultural_stories.all()
    return render(request, "culture/member_stories.html", {
        "user": user_obj, "stories": stories,
    })


@login_required
def story_create(request, user_id):
    """Create a story on behalf of a specific member (user_id in URL)."""
    user_obj = get_object_or_404(User, pk=user_id)

    if not (request.user == user_obj or request.user.is_staff):
        messages.error(request, "You can only add stories as yourself.")
        return redirect("member_stories", user_id=user_obj.id)

    if request.method == "POST":
        form = CulturalStoryForm(request.POST, request.FILES)
        if form.is_valid():
            story = form.save(commit=False)
            story.user = user_obj
            story.save()
            messages.success(request, f"Story “{story.title}” was published.")
            return redirect("story_detail", pk=story.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalStoryForm()

    return render(request, "culture/story_form.html", {
        "form": form, "action": "Create", "owner": user_obj,
    })


@login_required
def my_story_create(request):
    """Create a story for the currently logged-in user (/stories/add/)."""
    if request.method == "POST":
        form = CulturalStoryForm(request.POST, request.FILES)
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
        "form": form, "action": "Create", "owner": request.user,
    })


@login_required
def story_update(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)

    if not is_owner_or_staff(request.user, story):
        messages.error(request, "You can only edit your own stories.")
        return redirect("story_detail", pk=story.pk)

    if request.method == "POST":
        form = CulturalStoryForm(request.POST, request.FILES, instance=story)
        if form.is_valid():
            form.save()
            messages.success(request, "Story updated.")
            return redirect("story_detail", pk=story.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalStoryForm(instance=story)

    return render(request, "culture/story_form.html", {
        "form": form, "action": "Update", "owner": story.user,
    })


@login_required
def story_delete(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)

    if not is_owner_or_staff(request.user, story):
        messages.error(request, "You can only delete your own stories.")
        return redirect("story_detail", pk=story.pk)

    if request.method == "POST":
        story.delete()
        messages.info(request, "Story deleted.")
        return redirect("story_list")

    return render(request, "culture/story_delete.html", {"story": story})