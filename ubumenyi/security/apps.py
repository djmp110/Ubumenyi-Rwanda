from django.apps import AppConfig


class SecurityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "security"

    def ready(self):
        from . import admin_code  # noqa: F401  (registers its server check)
        from . import signals  # noqa: F401  (connects the login records)
