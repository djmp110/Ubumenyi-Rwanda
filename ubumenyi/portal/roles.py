"""Who is who, and what each role may add.

Student      reads, listens, takes quizzes, comments and likes.
Teacher      adds every kind of content and plans live sessions (staff).
Agent        brings people in; adds stories, pictures and events that an admin checks first.
Shareholder  sees the site's numbers, takes reports and sends suggestions.
Admin        checks and publishes, and sees the members (staff, group "Content admin").
The owner (superuser) is above all of them and is the only one who gives roles.
"""
from django.contrib.auth.models import Group

from security.roles import is_moderator

from .models import Membership

STAFF_GROUPS = {"teacher": "Teacher", "admin": "Content admin"}


def membership_of(user):
    """The person's choice, or None if they have not chosen yet."""
    if not user.is_authenticated:
        return None
    return getattr(user, "membership", None)


def role_key(user):
    """student, teacher, agent, shareholder or admin: the role that works right now."""
    if user.is_staff:
        # An account that is blocked, or not confirmed yet, has no permissions at all,
        # so for those the group says which kind of staff it is.
        publisher = (user.has_perm("learn.publish_lesson") if user.is_active
                     else user.groups.filter(name=STAFF_GROUPS["admin"]).exists())
        return "admin" if publisher else "teacher"
    membership = membership_of(user)
    # A staff role that was taken away leaves a student.
    if membership and membership.role in ("agent", "shareholder"):
        return membership.role
    return "student"


def is_agent(user):
    return user.is_authenticated and role_key(user) == "agent"


def is_shareholder(user):
    return user.is_authenticated and role_key(user) == "shareholder"


def may_contribute(user):
    """May add stories and events: staff at once, an agent after an admin's check."""
    return user.is_authenticated and (user.is_staff or is_agent(user))


def set_role(person, role):
    """Give a role. Only the owner's pages call this."""
    person.is_staff = role in STAFF_GROUPS
    person.save(update_fields=["is_staff"])
    person.user_permissions.clear()
    person.groups.clear()
    if person.is_staff:
        person.groups.add(Group.objects.get_or_create(name=STAFF_GROUPS[role])[0])
    membership, _ = Membership.objects.get_or_create(user=person)
    membership.role, membership.wanted = role, ""
    membership.save(update_fields=["role", "wanted"])
    person.membership = membership


def context(request):
    """For templates. Each answer is worked out only when a page asks for it."""
    user = request.user
    return {
        "may_contribute": lambda: may_contribute(user),
        "is_agent": lambda: is_agent(user),
        "is_shareholder": lambda: is_shareholder(user),
        "is_admin": lambda: is_moderator(user),
    }
