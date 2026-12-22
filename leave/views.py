from datetime import date

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import services
from .context import get_lang
from .forms import DelegationForm
from .models import LeaveRequest
from .translations import translate
from django.shortcuts import get_object_or_404, redirect, render

def notify(request, key):
    messages.success(request, translate(key, get_lang(request)))


def require_manager(request):
    if not request.user.employee.is_manager:
        raise PermissionDenied


@login_required
def home(request):
    if request.user.employee.is_manager:
        return redirect("approvals")
    return redirect("my_requests")


@login_required
def my_requests(request):
    requests = request.user.employee.requests.select_related("employee", "decided_by")
    return render(request, "leave/my_requests.html", {"requests": requests})


@login_required
def approvals(request):
    require_manager(request)
    me = request.user.employee
    today = services.get_today(request)
    pending = list(services.pending_for(me, today))

    delegated = []
    for delegation in services.active_delegations(me, today).select_related("manager"):
        items = [r for r in pending if r.employee.manager_id == delegation.manager_id]
        delegated.append({"delegation": delegation, "requests": items})

    decided = (
        LeaveRequest.objects.filter(Q(employee__manager=me) | Q(decided_by=me))
        .exclude(status=LeaveRequest.Status.PENDING)
        .select_related("employee", "decided_by")
        .order_by("-decided_at")
    )
    return render(
        request,
        "leave/approvals.html",
        {
            "team": [r for r in pending if r.employee.manager_id == me.id],
            "delegated": delegated,
            "decided": decided,
        },
    )


@login_required
@require_POST
def decide(request, pk, decision):
    status = {"approve": "approved", "reject": "rejected"}[decision]
    services.decide(request.user.employee, pk, status, services.get_today(request))
    notify(request, f"msg_{status}")
    return redirect("approvals")


@login_required
def delegation(request):
    require_manager(request)
    me = request.user.employee
    today = services.get_today(request)
    form = DelegationForm(request.POST or None, manager=me, today=today, lang=get_lang(request))
    if request.method == "POST" and form.is_valid():
        form.save()
        notify(request, "msg_delegated")
        return redirect("delegation")

    given = [
        {"item": d, "status": d.status_on(today)}
        for d in me.delegations_given.select_related("delegate")
    ]
    return render(request, "leave/delegation.html", {"form": form, "given": given})


@require_POST
def set_language(request, lang):
    request.session["lang"] = lang
    return redirect("home")


@login_required
@require_POST
def set_test_date(request):
    if not settings.DEMO_MODE:
        raise Http404
    request.session.pop("test_date", None)
    if "reset" not in request.POST:
        try:
            chosen = date.fromisoformat(request.POST.get("test_date", ""))
            request.session["test_date"] = chosen.isoformat()
        except ValueError:
            pass  
    return redirect("home")


def forbidden(request, exception=None):
    return render(request, "leave/403.html", status=403)


@login_required
@require_POST
def cancel_delegation(request, pk):
    require_manager(request)
    item = get_object_or_404(request.user.employee.delegations_given, pk=pk)
    if item.status_on(services.get_today(request)) == "ended":
        raise PermissionDenied
    item.delete()
    notify(request, "msg_cancelled")
    return redirect("delegation")