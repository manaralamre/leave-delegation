from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from leave.models import Delegation, Employee, LeaveRequest

PASSWORD = "demo1234"


class Command(BaseCommand):
    help = "Deletes all data and creates the demo data."

    @transaction.atomic
    def handle(self, *args, **options):
        LeaveRequest.objects.all().delete()
        Delegation.objects.all().delete()
        Employee.objects.update(manager=None)
        User.objects.all().delete()

        def person(username, name_en, name_ar, role="employee", manager=None):
            user = User.objects.create_user(username, password=PASSWORD)
            return Employee.objects.create(
                user=user, name_en=name_en, name_ar=name_ar, role=role, manager=manager
            )

        sara = person("sara", "Sara Ahmed", "سارة أحمد", "manager")
        omar = person("omar", "Omar Saleh", "عمر صالح", "manager", sara)
        huda = person("huda", "Huda Nasser", "هدى ناصر", "manager")
        khalid = person("khalid", "Khalid Ali", "خالد علي", manager=sara)
        noura = person("noura", "Noura Fahad", "نورة فهد", manager=sara)
        fahad = person("fahad", "Fahad Majed", "فهد ماجد", manager=omar)
        reem = person("reem", "Reem Yousef", "ريم يوسف", manager=huda)

        today = timezone.localdate()

        def day(offset):
            return today + timedelta(days=offset)

        for employee, leave_type, start, end in [
            (khalid, "annual", 20, 26),
            (noura, "sick", 1, 2),
            (omar, "annual", 30, 34),  # Omar must never see this one in his approvals
            (fahad, "emergency", 3, 3),
            (reem, "unpaid", 25, 29),
        ]:
            LeaveRequest.objects.create(
                employee=employee, leave_type=leave_type, start_date=day(start), end_date=day(end)
            )

        # Active now, and one that starts later
        Delegation.objects.create(
            manager=sara, delegate=omar, start_date=today, return_date=day(5)
        )
        Delegation.objects.create(
            manager=huda, delegate=omar, start_date=day(10), return_date=day(15)
        )

        self.stdout.write(f"Demo data created. Password for all users: {PASSWORD}")
        self.stdout.write(f"Sara -> Omar: active from {today}, return date {day(5)}")
        self.stdout.write(f"Huda -> Omar: active from {day(10)}, return date {day(15)}")
