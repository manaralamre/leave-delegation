from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, re_path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", LoginView.as_view(template_name="leave/login.html"), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("my-requests/", views.my_requests, name="my_requests"),
    path("approvals/", views.approvals, name="approvals"),
    re_path(
        r"^requests/(?P<pk>\d+)/(?P<decision>approve|reject)/$", views.decide, name="decide"
    ),
    path("delegation/", views.delegation, name="delegation"),
    re_path(r"^language/(?P<lang>ar|en)/$", views.set_language, name="set_language"),
    path("test-date/", views.set_test_date, name="set_test_date"),
    path("delegation/<int:pk>/cancel/", views.cancel_delegation, name="cancel_delegation"),
]
