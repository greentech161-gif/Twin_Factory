
from django.urls import path
from django.contrib.auth.views import LogoutView

from .views import (
    AccountLoginView,
    register_view,
    profile_view,
)

app_name = "accounts"

urlpatterns = [
    path(
        "login/",
        AccountLoginView.as_view(),
        name="login",
    ),
    path(
        "register/",
        register_view,
        name="register",
    ),
    path(
        "profile/",
        profile_view,
        name="profile",
    ),
    path(
        "logout/",
        LogoutView.as_view(),
        name="logout",
    ),
]