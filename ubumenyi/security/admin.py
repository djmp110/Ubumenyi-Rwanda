from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group, User

from . import audit
from .forms import AdminLoginForm
from .models import Attempt, AuditEvent, TwoFactor

admin.site.login_form = AdminLoginForm
admin.site.site_header = "Ubumenyi administration"
admin.site.site_title = "Ubumenyi"


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(AuditEvent)
class AuditEventAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "action", "actor_name", "target", "ip")
    list_filter = ("action",)
    search_fields = ("actor_name", "target", "ip")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Attempt)
class AttemptAdmin(ReadOnlyAdmin):
    """Delete the rows of a member to let them try again before the wait ends."""

    list_display = ("created_at", "kind", "key")
    list_filter = ("kind",)
    search_fields = ("key",)


@admin.register(TwoFactor)
class TwoFactorAdmin(ReadOnlyAdmin):
    """Delete a row to reset two-step login for someone who lost their phone."""

    list_display = ("user", "confirmed_at")
    fields = ("user", "confirmed_at")


def _give_role(request, users, name):
    group, _ = Group.objects.get_or_create(name=name)
    for user in users:
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        user.groups.add(group)
        audit.log(request, "role_given", f"{user.username}: {name}")


@admin.action(description="Make teacher (can write chapters, not publish)")
def make_teacher(modeladmin, request, queryset):
    _give_role(request, queryset, "Teacher")


@admin.action(description="Make content admin (can review and publish)")
def make_content_admin(modeladmin, request, queryset):
    _give_role(request, queryset, "Content admin")


@admin.action(description="Remove staff role")
def remove_role(modeladmin, request, queryset):
    for user in queryset.filter(is_superuser=False):
        user.is_staff = False
        user.save(update_fields=["is_staff"])
        user.groups.clear()
        audit.log(request, "role_removed", user.username)


class MemberAdmin(UserAdmin):
    actions = [make_teacher, make_content_admin, remove_role]

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            for name in ("make_teacher", "make_content_admin", "remove_role"):
                actions.pop(name, None)
        return actions

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        changed = {"is_staff", "is_superuser", "groups", "user_permissions", "is_active"}
        if changed & set(form.changed_data):
            audit.log(request, "user_rights_changed", form.instance.username)


admin.site.unregister(User)
admin.site.register(User, MemberAdmin)
