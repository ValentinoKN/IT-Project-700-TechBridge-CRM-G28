"""Checks for scheduling, reassignment and the shared list/export code."""
import csv
from datetime import datetime, timedelta, timezone as utc
from io import StringIO
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Activity, Company, Contact, Deal, FollowUp, Lead, User


class IntegrationChecks(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.rep = User.objects.create_user(username="east")
        cls.other = User.objects.create_user(username="west")
        cls.manager = User.objects.create_user(username="manager", role=User.MANAGER)
        cls.company = Company.objects.create(name="Demo", account_manager=cls.rep)
        cls.contact = cls.person("Imani", cls.rep)
        cls.second = cls.person("Alex", cls.rep)
        cls.foreign = cls.person("Jess", cls.other)
        cls.lead = Lead.objects.create(contact=cls.contact, source="Referral", assigned_to=cls.rep)

    @classmethod
    def person(cls, name, owner):
        return Contact.objects.create(first_name=name, last_name="Test", company=cls.company,
                                      email=f"{name}@example.test", assigned_to=owner)

    def setUp(self):
        self.client.force_login(self.rep)

    def task(self, contact, **changes):
        values = dict(contact=contact, assigned_to=contact.assigned_to, follow_up_type="Call",
                      scheduled_for=timezone.now(), notes="Quote")
        return FollowUp.objects.create(**{**values, **changes})

    def submit(self, item=None, **changes):
        route = reverse("followup_edit", args=[item.pk]) if item else reverse("followup_add")
        values = dict(contact=self.contact.pk, lead="", assigned_to=self.rep.pk, follow_up_type="Email",
                      scheduled_for="2027-01-04T14:35", status="Pending", notes="Follow up on quote")
        return self.client.post(route, {**values, **changes})

    def test_schedule_from_lead_and_display_local_datetime(self):
        response = self.client.get(reverse("followup_add"), {"contact": self.contact.pk, "lead": self.lead.pk})
        self.assertEqual(response.context["form"].initial["lead"], self.lead.pk)
        self.assertRedirects(self.submit(lead=self.lead.pk), reverse("followup_list"))
        task = FollowUp.objects.get()
        self.assertEqual(task.lead, self.lead)
        self.assertEqual(task.scheduled_for, datetime(2027, 1, 4, 12, 35, tzinfo=utc.utc))
        self.assertContains(self.client.get(reverse("followup_edit", args=[task.pk])), "2027-01-04T14:35")
        self.assertContains(self.client.get(reverse("followup_list")), "Follow up on quote")

    def test_reschedule_complete_cancel_and_reopen(self):
        task = self.task(self.contact)
        self.assertEqual(self.submit(task, status="Completed").status_code, 302)
        task.refresh_from_db()
        stamp = task.completed_at
        self.assertIsNotNone(stamp)
        self.submit(task, status="Completed", notes="Updated")
        task.refresh_from_db()
        self.assertEqual(task.completed_at, stamp)
        self.submit(task, status="Cancelled")
        task.refresh_from_db()
        self.assertIsNone(task.completed_at)
        self.assertEqual(task.status, "Cancelled")
        self.submit(task, scheduled_for="2027-01-05T09:00")
        task.refresh_from_db()
        self.assertEqual(task.status, "Pending")
        self.assertEqual(timezone.localtime(task.scheduled_for).day, 5)

    def test_one_pending_per_contact_in_form_and_database(self):
        first = self.task(self.contact)
        self.assertContains(self.submit(), "already has a pending follow-up")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.task(self.contact)
        self.assertEqual(self.submit(first, status="Completed").status_code, 302)
        self.assertEqual(self.submit().status_code, 302)
        self.assertEqual(FollowUp.objects.count(), 2)

    def test_invalid_contact_date_type_and_status(self):
        for field, value in [("contact", "bad"), ("scheduled_for", "bad"), ("follow_up_type", "Text"),
                             ("status", "Soon")]:
            with self.subTest(field=field):
                self.assertIn(field, self.submit(**{field: value}).context["form"].errors)
        self.assertFalse(FollowUp.objects.exists())

    def test_no_new_task_for_unassigned_contact_or_assignee(self):
        for values in ({"contact": self.foreign.pk}, {"assigned_to": self.other.pk}):
            self.assertEqual(self.submit(**values).status_code, 200)
        self.assertFalse(FollowUp.objects.exists())
        self.assertEqual(self.client.get(reverse("followup_add"), {"contact": self.foreign.pk}).status_code, 404)

    def test_lead_options_match_contact_and_owner_and_exclude_closed(self):
        for status, owner in [("Converted", self.rep), ("Lost", self.rep), ("New", self.other)]:
            lead = Lead.objects.create(contact=self.contact, source="Other", assigned_to=owner, status=status)
            self.assertIn("lead", self.submit(lead=lead.pk).context["form"].errors)
        self.assertIn("lead", self.submit(contact=self.second.pk, lead=self.lead.pk).context["form"].errors)
        url = reverse("followup_leads_for_contact")
        choices = self.client.get(url, {"contact_id": self.contact.pk}).json()["leads"]
        self.assertEqual([choice["id"] for choice in choices], [self.lead.pk])
        for key in [self.foreign.pk, "bad", "9" * 40]:
            self.assertEqual(self.client.get(url, {"contact_id": key}).status_code, 404)
        self.assertFalse(FollowUp.objects.exists())

    def test_saved_task_can_be_completed_after_lead_conversion_and_reassignment(self):
        task = self.task(self.contact, lead=self.lead)
        self.client.post(reverse("lead_convert", args=[self.lead.pk]))
        Contact.objects.filter(pk=self.contact.pk).update(assigned_to=self.other)
        Lead.objects.filter(pk=self.lead.pk).update(assigned_to=self.other)
        self.assertEqual(self.submit(task, lead=self.lead.pk, status="Completed").status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.lead, self.lead)
        self.assertIsNotNone(task.completed_at)
        self.assertIn("contact", self.submit(task, contact=self.foreign.pk).context["form"].errors)

    def test_lead_cannot_move_away_from_linked_task(self):
        self.task(self.contact, lead=self.lead)
        result = self.client.post(reverse("lead_edit", args=[self.lead.pk]), {
            "contact": self.second.pk, "source": "Website", "status": "New", "assigned_to": self.rep.pk,
        })
        self.assertContains(result, "Keep the original contact")
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.contact, self.contact)

    def test_task_visibility_and_manager_assignment(self):
        task = self.task(self.foreign, notes="Private item")
        url = reverse("followup_edit", args=[task.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.submit(task).status_code, 404)
        self.assertNotContains(self.client.get(reverse("followup_list")), "Private item")
        self.client.force_login(self.manager)
        self.assertContains(self.client.get(url), "Private item")
        self.assertEqual(self.submit(task, assigned_to=self.rep.pk).status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.assigned_to, self.rep)

    def test_dashboard_uses_local_calendar_days_and_only_visible_pending_tasks(self):
        midnight = datetime(2027, 1, 3, 22, 0, tzinfo=utc.utc)
        self.task(self.contact, scheduled_for=midnight - timedelta(minutes=1))
        self.task(self.second, scheduled_for=midnight)
        self.task(self.foreign, scheduled_for=midnight)
        self.task(self.person("Kay", self.rep), scheduled_for=midnight + timedelta(days=1))
        for status in ["Completed", "Cancelled"]:
            self.task(self.contact, scheduled_for=midnight, status=status)
        with patch("django.utils.timezone.now", return_value=midnight + timedelta(hours=11)):
            for user, count in [(self.rep, 1), (self.manager, 2)]:
                self.client.force_login(user)
                page = self.client.get(reverse("dashboard"))
                self.assertEqual(page.context["followup_due_today"], count)
                self.assertEqual(page.context["followup_overdue"], 1)
                self.assertEqual(page.context["followup_upcoming"], 1)

    def test_followup_export_and_search_across_pages(self):
        for n in range(27):
            self.task(self.person(f"Name{n}", self.rep), notes="=Quote")
        self.task(self.foreign, notes="Quote withheld")
        self.task(self.contact, notes="Different", lead=self.lead)
        page = self.client.get(reverse("followup_list"), {"q": "quote", "page": 2})
        self.assertEqual(len(page.context["followups"]), 2)
        self.assertContains(page, "q=quote&amp;page=1")
        source = self.client.get(reverse("followup_list"), {"q": "referral"})
        self.assertEqual(len(source.context["followups"]), 1)
        export = self.client.get(reverse("export_csv", args=["followups"]), {"q": "quote", "page": 2})
        rows = list(csv.reader(StringIO(export.content.decode())))
        self.assertEqual(len(rows), 28)
        self.assertTrue(all(row[4] == "'=Quote" and row[-1] == self.rep.username for row in rows[1:]))

    def test_activity_search_fields_on_second_page(self):
        deal = Deal.objects.create(title="Printer repair", contact=self.contact, owner=self.rep)
        for n in range(26):
            Activity.objects.create(contact=self.contact, owner=self.rep, activity_type="Call", detail=f"Price {n}")
        Activity.objects.create(deal=deal, owner=self.rep, activity_type="Email", detail="PDF sent")
        for term in ("price", "call", "IMANI", "test"):
            page = self.client.get(reverse("activity_list"), {"q": term, "page": 2})
            self.assertEqual(page.context["page_obj"].paginator.count, 26)
            self.assertEqual(len(page.context["activities"]), 1)
            self.assertContains(page, f"q={term}&amp;page=1")
        page = self.client.get(reverse("activity_list"), {"q": "printer"})
        self.assertEqual(page.context["activities"][0].deal, deal)

    def test_followup_pages_require_login(self):
        self.client.logout()
        for route in ["followup_add", "followup_list", "followup_leads_for_contact"]:
            self.assertEqual(self.client.get(reverse(route)).status_code, 302)
