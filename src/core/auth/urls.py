from django.urls import path

from core.auth import views

urlpatterns = [
    path("register", views.RegisterView.as_view(), name="register"),
    path("login", views.LoginView.as_view(), name="login"),
    path("logout", views.LogoutView.as_view(), name="logout"),
    path("logout-all", views.LogoutAllView.as_view(), name="logout-all"),
    path("password-reset", views.PasswordResetRequestView.as_view(), name="password-reset"),
    path(
        "password-reset-complete",
        views.PasswordResetCompleteView.as_view(),
        name="password-reset-complete",
    ),
    path("confirm-email", views.ConfirmEmailView.as_view(), name="confirm-email"),
    path("me", views.MeView.as_view(), name="me"),
]
