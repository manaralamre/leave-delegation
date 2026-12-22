from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Delegation, Employee, LeaveRequest
from .translations import TEXT

class DelegationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)
        cls.today = timezone.localdate()
        cls.khalid_request = LeaveRequest.objects.get(employee__user__username="khalid")

    def employee(self, username):
        return Employee.objects.get(user__username=username)

    def login(self, username, day_offset=None):
        self.client.logout()
        self.client.login(username=username, password="demo1234")
        if day_offset is not None:
            day = self.today + timedelta(days=day_offset)
            self.client.post(reverse("set_test_date"), {"test_date": day.isoformat()})

    def approve(self, leave_request):
        return self.client.post(reverse("decide", args=[leave_request.pk, "approve"]))

    def delegate(self, username, start, end):
        return self.client.post(
            reverse("delegation"),
            {
                "delegate": self.employee(username).pk,
                "start_date": self.today + timedelta(days=start),
                "return_date": self.today + timedelta(days=end),
            },
        )

    def test_active_only_from_start_until_day_before_return(self):
        for offset, active in [(-1, False), (0, True), (4, True), (5, False)]:
            with self.subTest(offset=offset):
                self.login("omar", offset)
                response = self.client.get(reverse("approvals"))
                self.assertEqual(bool(response.context["delegated"]), active)
                self.assertEqual("خالد علي" in response.content.decode(), active)

    def test_delegate_can_approve_while_active(self):
        self.login("omar", 4)
        self.assertRedirects(self.approve(self.khalid_request), reverse("approvals"))
        self.khalid_request.refresh_from_db()
        self.assertEqual(self.khalid_request.status, "approved")
        self.assertTrue(self.khalid_request.decided_by_delegate)

    def test_delegate_is_blocked_on_return_date(self):
        self.login("omar", 5)
        self.assertEqual(self.approve(self.khalid_request).status_code, 403)

    def test_other_manager_and_employee_are_blocked(self):
        for username in ["huda", "khalid", "noura"]:
            with self.subTest(username=username):
                self.login(username)
                self.assertEqual(self.approve(self.khalid_request).status_code, 403)
        self.khalid_request.refresh_from_db()
        self.assertEqual(self.khalid_request.status, "pending")

    def test_employee_cannot_open_manager_screens(self):
        self.login("khalid")
        self.assertEqual(self.client.get(reverse("approvals")).status_code, 403)
        self.assertEqual(self.client.get(reverse("delegation")).status_code, 403)

    def test_delegate_cannot_approve_own_leave(self):
        own = LeaveRequest.objects.get(employee__user__username="omar")
        self.login("omar")
        self.assertEqual(self.approve(own).status_code, 403)

    def test_request_cannot_be_decided_twice(self):
        self.login("sara")
        self.approve(self.khalid_request)
        self.assertEqual(self.approve(self.khalid_request).status_code, 403)

    def test_form_validation(self):
        self.login("omar")
        cases = [
            (("omar", 1, 3), "delegate", "err_self"),
            (("khalid", 1, 3), "delegate", "err_not_manager"),
            (("huda", 3, 3), "return_date", "err_return_date"),
            (("huda", 3, 2), "return_date", "err_return_date"),
            (("huda", -1, 2), "start_date", "err_past"),
        ]
        for data, field, error in cases:
            with self.subTest(data=data):
                response = self.delegate(*data)
                self.assertEqual(response.status_code, 200)
                self.assertIn(error, response.context["form"].errors[field])

    def test_overlap_is_rejected_but_back_to_back_is_allowed(self):
        self.login("sara")
        response = self.delegate("huda", 4, 8)
        self.assertIn("err_overlap", response.context["form"].errors["start_date"])
        self.assertRedirects(self.delegate("huda", 5, 8), reverse("delegation"))
        self.assertEqual(Delegation.objects.filter(manager=self.employee("sara")).count(), 2)

    def test_arabic_is_rtl_and_english_is_ltr(self):
        self.login("sara")
        self.assertContains(self.client.get(reverse("approvals")), 'lang="ar" dir="rtl"')
        self.client.post(reverse("set_language", args=["en"]))
        self.assertContains(self.client.get(reverse("approvals")), 'lang="en" dir="ltr"')

    def test_arabic_is_rtl_and_english_is_ltr(self):
        self.login("sara")
        self.assertContains(self.client.get(reverse("approvals")), 'lang="ar" dir="rtl"')
        self.client.post(reverse("set_language", args=["en"]))
        self.assertContains(self.client.get(reverse("approvals")), 'lang="en" dir="ltr"')

    def test_both_languages_have_the_same_keys(self):
        self.assertEqual(TEXT["en"].keys(), TEXT["ar"].keys())

    def test_manager_can_cancel_own_delegation_only(self):
        item = Delegation.objects.get(manager=self.employee("sara"))
        url = reverse("cancel_delegation", args=[item.pk])

        self.login("huda")
        self.assertEqual(self.client.post(url).status_code, 404)

        self.login("sara")
        self.assertRedirects(self.client.post(url), reverse("delegation"))

        self.login("omar")
        self.assertEqual(self.approve(self.khalid_request).status_code, 403)
