"""Business rules. Views call these functions and never repeat the rules."""

from datetime import date

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.utils import timezone

from .models import Delegation, LeaveRequest


def get_today(request):
    """Today's date, or the test date chosen by the reviewer in demo mode."""
    if settings.DEMO_MODE and request.session.get("test_date"):
        return date.fromisoformat(request.session["test_date"])
    return timezone.localdate()


def active_delegations(delegate, today):
    # The return date itself is not included: the manager is back on that day.
    return Delegation.objects.filter(
        delegate=delegate, start_date__lte=today, return_date__gt=today
    )


def pending_for(employee, today):
    manager_ids = [d.manager_id for d in active_delegations(employee, today)]
    if employee.is_manager:
        manager_ids.append(employee.id)

    requests = LeaveRequest.objects.filter(
        employee__manager_id__in=manager_ids, status="pending"
    )
    return requests.exclude(employee=employee).select_related("employee__manager")

def decide(employee, request_id, new_status, today):
    """Approve or reject. The permission is checked here, not only in the screen."""
    if not pending_for(employee, today).filter(pk=request_id).exists():
        raise PermissionDenied
    # Filtering by status again stops two people deciding the same request.
    updated = LeaveRequest.objects.filter(
        pk=request_id, status=LeaveRequest.Status.PENDING
    ).update(status=new_status, decided_by=employee, decided_at=timezone.now())
    if not updated:
        raise PermissionDenied
