from django.conf import settings

from .services import get_today


def get_lang(request):
    return request.session.get("lang", "ar")


def app_context(request):
    lang = get_lang(request)
    return {
        "lang": lang,
        "direction": "rtl" if lang == "ar" else "ltr",
        "me": getattr(request.user, "employee", None),
        "today": get_today(request),
        "test_date_on": "test_date" in request.session,
        "demo_mode": settings.DEMO_MODE,
    }
