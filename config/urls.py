from django.urls import include, path

urlpatterns = [path("", include("leave.urls"))]

handler403 = "leave.views.forbidden"
