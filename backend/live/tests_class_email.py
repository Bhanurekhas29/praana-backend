from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User, UserSettings
from activity.models import OutreachLog
from plans.models import Plan, Subscription

from . import class_email
from .models import LiveClass

PASSWORD = "Lotus-Flow-2026"
PLAIN_STATIC = {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}


def member(email, name, pro=False, verified=True, reminders=True, **extra):
    user = User.objects.create_user(email=email, password=PASSWORD, name=name, email_verified=verified, **extra)
    if not reminders:
        UserSettings.objects.update_or_create(user=user, defaults={"class_reminders": False})
    if pro:
        plan, _ = Plan.objects.get_or_create(code="yearly", defaults=dict(name="Yearly", price=1999, duration_days=365))
        Subscription.objects.create(user=user, plan=plan, started_at=timezone.now() - timedelta(days=5),
                                    current_period_end=timezone.now() + timedelta(days=100))
    return user


def make_class(access="free", hours=3, **extra):
    return LiveClass.objects.create(title="Morning Flow", starts_at=timezone.now() + timedelta(hours=hours), duration_min=45,
                                    zoom_url="https://example.com/zoom-test", access=access, **extra)


class WhoGetsTheLinkTests(TestCase):
    def setUp(self):
        self.free = member("free@example.com", "Free One")
        self.pro = member("pro@example.com", "Pro One", pro=True)
        self.no_mail = member("nomail@example.com", "Unverified", verified=False)
        self.opted_out = member("quiet@example.com", "Opted Out", reminders=False)
        self.staff = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.gone = member("gone@example.com", "Gone")
        User.objects.filter(pk=self.gone.pk).update(is_active=False)

    def emails(self, klass):
        return sorted(class_email.recipients(klass).values_list("email", flat=True))

    def test_a_free_class_goes_to_every_allowed_member_but_not_staff_unverified_opted_out_or_inactive(self):
        self.assertEqual(self.emails(make_class("free")), ["free@example.com", "pro@example.com"])

    def test_a_pro_class_goes_to_pro_members_only(self):
        self.assertEqual(self.emails(make_class("pro")), ["pro@example.com"])

    def test_an_ended_pro_plan_is_not_pro(self):
        Subscription.objects.filter(user=self.pro).update(current_period_end=timezone.now() - timedelta(days=1))
        self.assertEqual(self.emails(make_class("pro")), [])

    def test_cancelled_finished_and_linkless_classes_are_blocked(self):
        self.assertIsNone(class_email.blocked_reason(make_class()))
        self.assertIn("cancelled", class_email.blocked_reason(make_class(is_cancelled=True)))
        self.assertIn("finished", class_email.blocked_reason(make_class(hours=-5)))
        linkless = make_class()
        linkless.zoom_url = ""
        self.assertIn("no Zoom link", class_email.blocked_reason(linkless))

    def test_sending_a_blocked_class_raises(self):
        with self.assertRaises(ValueError):
            class_email.send_link(make_class(is_cancelled=True), self.staff)


@override_settings(STORAGES=PLAIN_STATIC)  # the test run has no collected-static manifest
class EmailLinkPageTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)
        self.a = member("a@example.com", "Asha Rao")
        self.b = member("b@example.com", "Ben Joseph", pro=True)
        self.klass = make_class("free")
        self.url = reverse("admin:live_liveclass_email", args=[self.klass.pk])

    def post(self, what, url=None):
        return self.client.post(url or self.url, {"what": what})

    def test_the_page_shows_the_count_and_the_email(self):
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["count"], 2)
        self.assertContains(res, "Morning Flow")
        self.assertContains(res, "https://example.com/zoom-test")
        self.assertContains(res, "Send to 2 members")

    def test_the_class_list_links_to_it_unless_the_class_cannot_be_emailed(self):
        from django.contrib import admin as django_admin

        model_admin = django_admin.site._registry[LiveClass]
        self.assertIn(self.url, model_admin.email_link(self.klass))
        self.klass.is_cancelled = True
        self.assertIn("Not available", model_admin.email_link(self.klass))

    def test_sending_mails_each_member_their_own_email_with_the_link_and_logs_it(self):
        res = self.post("all")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["a@example.com", "b@example.com"])
        self.assertTrue(all(len(m.to) == 1 for m in mail.outbox))
        mail_a = next(m for m in mail.outbox if m.to == ["a@example.com"])
        self.assertIn("Hi Asha,", mail_a.body)
        self.assertIn("https://example.com/zoom-test", mail_a.body)
        self.assertIn("Class reminders", mail_a.body)  # how to switch it off
        self.assertNotIn("/email/unsubscribe/", mail_a.body)  # class emails use their own switch, not the promo unsubscribe
        row = OutreachLog.objects.get()
        self.assertEqual((row.sent, row.failed, row.sent_by), (2, 0, self.boss))
        self.assertTrue(row.audience.startswith("Class link: Morning Flow"))

    def test_sending_again_warns_that_it_was_already_sent(self):
        self.post("all")
        res = self.client.get(self.url)
        self.assertContains(res, "already emailed")
        self.assertEqual(res.context["previous"].sent, 2)

    def test_a_test_goes_only_to_the_admin_and_does_not_count_as_sent(self):
        res = self.post("test")
        self.assertEqual(res.status_code, 302)
        self.assertEqual([m.to for m in mail.outbox], [["boss@example.com"]])
        self.assertTrue(OutreachLog.objects.get().audience.startswith("Class link test:"))
        self.assertIsNone(self.client.get(self.url).context["previous"])

    def test_a_pro_class_never_reaches_a_free_member(self):
        pro_class = make_class("pro")
        self.post("all", reverse("admin:live_liveclass_email", args=[pro_class.pk]))
        self.assertEqual([m.to for m in mail.outbox], [["b@example.com"]])

    def test_a_cancelled_class_cannot_be_sent_even_by_posting_directly(self):
        self.klass.is_cancelled = True
        self.klass.save()
        self.assertContains(self.client.get(self.url), "cancelled")
        self.post("all")
        self.assertEqual(mail.outbox, [])
        self.assertEqual(OutreachLog.objects.count(), 0)

    def test_only_staff_can_open_it(self):
        self.client.logout()
        self.client.force_login(self.a)
        self.assertNotEqual(self.client.get(self.url).status_code, 200)
        self.post("all")
        self.assertEqual(mail.outbox, [])


from activity.models import EmailSettings  # noqa: E402  (kept next to the tests that use it)


def turn_on(minutes=30):
    EmailSettings.objects.update_or_create(pk=1, defaults={"class_reminder_enabled": True, "class_reminder_minutes": minutes})


class AutomaticReminderTests(TestCase):
    def setUp(self):
        self.a = member("a@example.com", "Asha Rao")
        self.b = member("b@example.com", "Ben Joseph", pro=True)

    def test_switched_off_sends_nothing_but_records_that_the_scheduler_checked(self):
        make_class(hours=0.3)
        self.assertEqual(class_email.run_class_reminders(), [])
        self.assertEqual(mail.outbox, [])
        self.assertIsNotNone(EmailSettings.load().class_reminder_last_run_at)

    def test_only_classes_inside_the_chosen_time_get_their_link(self):
        turn_on(30)
        soon = make_class(hours=0.3)                          # 18 minutes away: due
        make_class(hours=2)                                    # too far away
        make_class(hours=-0.1)                                 # already started
        make_class(hours=0.3, is_cancelled=True)               # cancelled
        logs = class_email.run_class_reminders()
        self.assertEqual(len(logs), 1)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["a@example.com", "b@example.com"])
        self.assertEqual(logs[0].audience, class_email.audience_label(soon))

    def test_each_class_is_sent_only_once_however_often_the_scheduler_runs(self):
        turn_on(30)
        make_class(hours=0.3)
        class_email.run_class_reminders()
        class_email.run_class_reminders()
        class_email.run_class_reminders()
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(OutreachLog.objects.count(), 1)

    def test_a_class_already_emailed_by_hand_is_not_sent_again(self):
        turn_on(30)
        klass = make_class(hours=0.3)
        class_email.send_link(klass, None)
        mail.outbox.clear()
        class_email.run_class_reminders()
        self.assertEqual(mail.outbox, [])

    def test_a_test_email_does_not_stop_the_real_one(self):
        turn_on(30)
        boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        klass = make_class(hours=0.3)
        class_email.send_link(klass, boss, only_to=boss)
        mail.outbox.clear()
        class_email.run_class_reminders()
        self.assertEqual(len(mail.outbox), 2)

    def test_a_send_that_failed_for_everyone_is_tried_again(self):
        turn_on(30)
        klass = make_class(hours=0.3)
        OutreachLog.objects.create(audience=class_email.audience_label(klass), subject="x", message="x", sent=0, failed=2)
        class_email.run_class_reminders()
        self.assertEqual(len(mail.outbox), 2)

    def test_a_pro_class_only_reaches_pro_members(self):
        turn_on(30)
        make_class("pro", hours=0.3)
        class_email.run_class_reminders()
        self.assertEqual([m.to for m in mail.outbox], [["b@example.com"]])

    def test_no_recipients_means_no_email_and_no_log(self):
        turn_on(30)
        User.objects.all().delete()
        make_class(hours=0.3)
        self.assertEqual(class_email.run_class_reminders(), [])
        self.assertEqual(OutreachLog.objects.count(), 0)

    def test_the_coming_up_list_says_what_will_happen_to_each_class(self):
        sent = make_class(hours=0.3)
        class_email.send_link(sent, None)
        later = make_class(hours=5)
        cancelled = make_class(hours=6, is_cancelled=True)
        rows = {r["klass"].pk: r for r in class_email.upcoming_rows(30)}
        self.assertEqual(rows[sent.pk]["state"], "sent")
        self.assertEqual(rows[later.pk]["state"], "later")
        self.assertIn("Sends", rows[later.pk]["label"])
        self.assertEqual(rows[cancelled.pk]["state"], "skipped")
        self.assertEqual(rows[later.pk]["count"], 2)


@override_settings(CRON_SECRET="s3cret")
class SchedulerLinkTests(TestCase):
    URL = "/api/v1/internal/run-recurring-email/"

    def setUp(self):
        member("a@example.com", "Asha Rao")
        turn_on(30)
        make_class(hours=0.3)

    def test_without_the_secret_nothing_runs(self):
        self.assertEqual(self.client.post(self.URL).status_code, 403)
        self.assertEqual(mail.outbox, [])

    def test_with_the_secret_the_zoom_links_go_out_and_the_answer_says_so(self):
        res = self.client.post(self.URL, HTTP_X_CRON_SECRET="s3cret")
        self.assertEqual(res.status_code, 200)
        self.assertEqual((res.json()["class_links"], res.json()["class_link_emails"]), (1, 1))
        self.assertEqual(len(mail.outbox), 1)

    def test_the_management_command_does_the_same(self):
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        call_command("send_recurring_emails", stdout=out)
        self.assertIn("Zoom links: 1 class(es), 1 email(s).", out.getvalue())


@override_settings(STORAGES=PLAIN_STATIC, CRON_SECRET="s3cret")
class HubCardTests(TestCase):
    HUB = "/admin/activity/emailsettings/"

    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)
        member("a@example.com", "Asha Rao")

    def test_the_card_shows_the_switch_the_choices_and_the_coming_up_list(self):
        make_class(hours=5)
        res = self.client.get(self.HUB)
        self.assertContains(res, "Zoom link before each class")
        self.assertContains(res, "30 minutes before")
        self.assertContains(res, "Morning Flow")
        self.assertContains(res, "Switched off")

    def test_the_switch_and_the_time_are_saved(self):
        self.client.post(self.HUB, {"action": "toggle_class_reminders", "on": "1"})
        self.client.post(self.HUB, {"action": "save_class_reminders", "c_minutes": "60"})
        row = EmailSettings.load()
        self.assertEqual((row.class_reminder_enabled, row.class_reminder_minutes), (True, 60))
        self.client.post(self.HUB, {"action": "toggle_class_reminders", "on": "0"})
        self.assertFalse(EmailSettings.load().class_reminder_enabled)

    def test_a_time_that_is_not_on_the_list_is_refused(self):
        self.client.post(self.HUB, {"action": "save_class_reminders", "c_minutes": "7"})
        self.client.post(self.HUB, {"action": "save_class_reminders", "c_minutes": "abc"})
        self.assertEqual(EmailSettings.load().class_reminder_minutes, 30)

    def test_check_now_needs_the_switch_and_then_sends_what_is_due(self):
        make_class(hours=0.3)
        self.client.post(self.HUB, {"action": "class_reminders_check"})
        self.assertEqual(mail.outbox, [])
        turn_on(30)
        self.client.post(self.HUB, {"action": "class_reminders_check"})
        self.assertEqual([m.to for m in mail.outbox], [["a@example.com"]])

    def test_without_a_cron_secret_the_card_says_nothing_runs_by_itself(self):
        with override_settings(CRON_SECRET=""):
            self.assertContains(self.client.get(self.HUB), "CRON_SECRET")
