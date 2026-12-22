from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Employee(models.Model):
    class Role(models.TextChoices):
        EMPLOYEE = "employee"
        MANAGER = "manager"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name_en = models.CharField(max_length=100)
    name_ar = models.CharField(max_length=100)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.EMPLOYEE)
    manager = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="team"
    )

    def __str__(self):
        return self.name_en

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER


class LeaveRequest(models.Model):
    class Type(models.TextChoices):
        ANNUAL = "annual"
        SICK = "sick"
        EMERGENCY = "emergency"
        UNPAID = "unpaid"

    class Status(models.TextChoices):
        PENDING = "pending"
        APPROVED = "approved"
        REJECTED = "rejected"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="requests")
    leave_type = models.CharField(max_length=10, choices=Type.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)

    decided_by = models.ForeignKey(
        Employee, null=True, blank=True, on_delete=models.PROTECT, related_name="decisions"
    )
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["start_date", "id"]

    @property
    def decided_by_delegate(self):
        return self.decided_by_id is not None and self.decided_by_id != self.employee.manager_id


class Delegation(models.Model):
    """Active from start_date until the day before return_date."""

    manager = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="delegations_given"
    )
    delegate = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="delegations_received"
    )
    start_date = models.DateField()
    return_date = models.DateField()

    class Meta:
        ordering = ["start_date", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(return_date__gt=F("start_date")), name="return_after_start"
            ),
            models.CheckConstraint(
                condition=~Q(manager=F("delegate")), name="not_delegated_to_self"
            ),
        ]

    def clean(self):
        errors = {}
        if self.delegate_id:
            if self.delegate_id == self.manager_id:
                errors["delegate"] = "err_self"
            elif not self.delegate.is_manager:
                errors["delegate"] = "err_not_manager"
        if self.start_date and self.return_date:
            if self.return_date <= self.start_date:
                errors["return_date"] = "err_return_date"
            elif self.overlaps_another():
                errors["start_date"] = "err_overlap"
        if errors:
            raise ValidationError(errors)

    def overlaps_another(self):
        return (
            Delegation.objects.filter(
                manager_id=self.manager_id,
                start_date__lt=self.return_date,
                return_date__gt=self.start_date,
            )
            .exclude(pk=self.pk)
            .exists()
        )

    @property
    def last_day(self):
        return self.return_date - timedelta(days=1)

    def status_on(self, day):
        if day < self.start_date:
            return "upcoming"
        if day < self.return_date:
            return "active"
        return "ended"
