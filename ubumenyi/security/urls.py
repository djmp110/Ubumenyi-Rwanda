from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("signup/check-your-email/", views.signup_done, name="signup_done"),
    path("verify-email/resend/", views.resend_verification, name="resend_verification"),
    path("verify-email/<str:token>/", views.verify_email, name="verify_email"),
    path("login/", views.LoginView.as_view(), name="login"),

    path("password-reset/", views.PasswordResetView.as_view(), name="password_reset"),
    path("password-reset/sent/", auth_views.PasswordResetDoneView.as_view(
        template_name="culture/password_reset_done.html"), name="password_reset_done"),
    path("password-reset/finished/", auth_views.PasswordResetCompleteView.as_view(
        template_name="culture/password_reset_complete.html"), name="password_reset_complete"),
    path("password-reset/<uidb64>/<token>/", views.PasswordResetConfirmView.as_view(),
         name="password_reset_confirm"),
    path("password/", views.PasswordChangeView.as_view(), name="password_change"),

    path("two-factor/", views.two_factor_verify, name="two_factor_verify"),
    path("two-factor/setup/", views.two_factor_setup, name="two_factor_setup"),
    path("two-factor/off/", views.two_factor_disable, name="two_factor_disable"),
    path("two-factor/recovery-codes/", views.recovery_codes, name="recovery_codes"),

    path("account/", views.account, name="account"),
    path("account/download/", views.export_data, name="export_data"),
    path("account/delete/", views.delete_account, name="delete_account"),
    path("privacy/", views.privacy_notice, name="privacy"),
]
