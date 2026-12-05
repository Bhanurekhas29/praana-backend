from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User, UserSettings
from live.models import LiveClass
from plans.models import Plan, Subscription

from . import outreach
from .models import ClassAbsence, DailyAttendance, EmailSettings, OutreachLog, PracticeLog
from .services import compute_stats, day_status, mark_present

BASE = "/api/v1"
PASSWORD = "Lotus-Flow-2026"


def make_member(email="a@example.com", name="Asha", joined_days_ago=30, pro=False):
    user = User.objects.create_user(email=email, password=PASSWORD, name=name,
                                    date_joined=timezone.now() - timedelta(days=joined_days_ago))
    if pro:
        plan, _ = Plan.objects.get_or_create(code="yearly", defaults=dict(name="Yearly", price=1999, duration_days=365))
        Subscription.objects.create(user=user, plan=plan, started_at=timezone.now() - timedelta(days=5),
                                    current_period_end=timezone.now() + timedelta(days=100))
    return user


class WeekStatusTests(TestCase):
    def test_rules_for_each_kind_of_day(self):
        today, joined = timezone.localdate(), timezone.localdate() - timedelta(days=10)
        past = today - timedelta(days=2)
        self.assertEqual(day_status(today + timedelta(days=1), today, joined, None, 0), "upcoming")
        self.assertEqual(day_status(joined - timedelta(days=1), today, joined, None, 0), "none")
        self.assertEqual(day_status(past, today, joined, None, 0), "absent")
        self.assertEqual(day_status(past, today, joined, None, 15), "present")  # older data: practised, never signed in
        self.assertEqual(day_status(past, today, joined, "absent", 15), "absent")  # admin choice wins
        self.assertEqual(day_status(past, today, joined, "present", 0), "present")
        self.assertEqual(day_status(today, today, joined, None, 0), "pending")

    def test_week_in_the_stats_carries_a_status(self):
        user = make_member()
        mark_present(user)
        week = compute_stats(user)["week"]
        self.assertEqual(len(week), 7)
        today = next(d for d in week if d["is_today"])
        self.assertEqual(today["status"], "present")
        self.assertTrue(all(d["status"] == "upcoming" for d in week if d["is_future"]))

    def test_marking_present_twice_makes_one_row_and_keeps_an_admin_absence(self):
        user = make_member()
        day = timezone.localdate()
        DailyAttendance.objects.create(user=user, day=day, status="absent", source="admin")
        mark_present(user)
        mark_present(user)
        row = DailyAttendance.objects.get(user=user, day=day)
        self.assertEqual((row.status, row.source), ("absent", "admin"))


class SignInMarksPresentTests(APITestCase):
    def test_login_and_opening_the_app_mark_today_present(self):
        user = make_member()
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": PASSWORD})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(DailyAttendance.objects.filter(user=user, status="present", source="login").count(), 1)
        DailyAttendance.objects.all().delete()
        self.client.force_authenticate(user)
        self.client.get(f"{BASE}/me/")
        self.assertEqual(DailyAttendance.objects.filter(user=user).count(), 1)

    def test_a_wrong_password_marks_nothing(self):
        user = make_member()
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": "nope-nope-1"})
        self.assertEqual(res.status_code, 401)
        self.assertFalse(DailyAttendance.objects.exists())


PLAIN_STATIC = {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}


@override_settings(STORAGES=PLAIN_STATIC)  # the test run has no collected-static manifest
class AdminAttendanceTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)
        self.member = make_member()

    def test_grid_lists_members_and_flips_a_past_day(self):
        res = self.client.get("/admin/activity/dailyattendance/grid/")
        self.assertContains(res, "a@example.com")
        day = timezone.localdate() - timedelta(days=1)
        # yesterday has no sign-in, so it shows absent; one click makes it present
        self.client.post("/admin/activity/dailyattendance/grid/", {"user": self.member.pk, "day": day.isoformat(), "week": day.isoformat()})
        row = DailyAttendance.objects.get(user=self.member, day=day)
        self.assertEqual((row.status, row.source), ("present", "admin"))
        self.client.post("/admin/activity/dailyattendance/grid/", {"user": self.member.pk, "day": day.isoformat(), "week": day.isoformat()})
        self.assertEqual(DailyAttendance.objects.get(user=self.member, day=day).status, "absent")

    def test_future_days_and_days_before_joining_cannot_be_marked(self):
        future = timezone.localdate() + timedelta(days=2)
        before = timezone.localdate() - timedelta(days=60)
        for day in (future, before):
            res = self.client.post("/admin/activity/dailyattendance/grid/", {"user": self.member.pk, "day": day.isoformat()})
            self.assertEqual(res.status_code, 403)
        self.assertFalse(DailyAttendance.objects.exists())

    def test_a_non_admin_cannot_open_the_grid_or_change_anything(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get("/admin/activity/dailyattendance/grid/").status_code, 302)  # sent to the admin login
        self.client.post("/admin/activity/dailyattendance/grid/", {"user": self.member.pk, "day": timezone.localdate().isoformat()})
        self.assertFalse(DailyAttendance.objects.exists())

    def test_class_attendance_starts_all_present_and_toggles_one_member_absent(self):
        other = make_member("b@example.com", "Ravi")
        klass = LiveClass.objects.create(title="Morning flow", starts_at=timezone.now() + timedelta(days=1), zoom_url="https://zoom.us/j/1")
        url = f"/admin/live/liveclass/{klass.pk}/attendance/"
        res = self.client.get(url)
        self.assertEqual(res.context["present"], 3)  # Boss, Asha, Ravi
        self.client.post(url, {"user": other.pk})
        self.assertTrue(ClassAbsence.objects.filter(live_class=klass, user=other).exists())
        self.assertEqual(self.client.get(url).context["absent"], 1)
        self.client.post(url, {"user": other.pk})  # click again to undo
        self.assertFalse(ClassAbsence.objects.exists())

    def test_a_pro_class_only_lists_pro_members_and_ignores_outsiders(self):
        pro = make_member("p@example.com", "Pro", pro=True)
        klass = LiveClass.objects.create(title="Pro flow", access="pro", starts_at=timezone.now() + timedelta(days=1), zoom_url="https://zoom.us/j/2")
        url = f"/admin/live/liveclass/{klass.pk}/attendance/"
        names = [r["member"].email for r in self.client.get(url).context["rows"]]
        self.assertEqual(names, [pro.email])
        res = self.client.post(url, {"user": self.member.pk})  # a free member is not on the list
        self.assertEqual(res.status_code, 403)
        self.assertFalse(ClassAbsence.objects.exists())


@override_settings(STORAGES=PLAIN_STATIC)
class AdminPagesTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)

    def test_the_week_grid_is_paged_and_a_toggle_returns_to_the_same_page(self):
        for i in range(24):
            make_member(f"m{i:02d}@example.com", f"Member {i:02d}")
        first = self.client.get("/admin/activity/dailyattendance/grid/")
        self.assertEqual(len(first.context["table"]), 20)
        self.assertEqual(first.context["page_obj"].paginator.num_pages, 2)
        second = self.client.get("/admin/activity/dailyattendance/grid/?page=2")
        self.assertEqual(len(second.context["table"]), 5)
        day = timezone.localdate() - timedelta(days=1)
        user = second.context["table"][0]["member"]
        res = self.client.post("/admin/activity/dailyattendance/grid/", {"user": user.pk, "day": day.isoformat(), "week": day.isoformat(), "page": "2"})
        self.assertIn("page=2", res["Location"])

    def test_the_class_page_is_paged_and_totals_cover_every_page(self):
        members = [make_member(f"c{i:02d}@example.com", f"Member {i:02d}") for i in range(30)]
        klass = LiveClass.objects.create(title="Big class", starts_at=timezone.now() + timedelta(days=1), zoom_url="https://zoom.us/j/3")
        ClassAbsence.objects.create(live_class=klass, user=members[29])  # lands on page 2
        url = f"/admin/live/liveclass/{klass.pk}/attendance/"
        first = self.client.get(url)
        self.assertEqual(len(first.context["rows"]), 25)
        self.assertEqual((first.context["present"], first.context["absent"]), (30, 1))  # 31 with Boss
        self.assertEqual(len(self.client.get(url + "?page=2").context["rows"]), 6)

    def test_the_class_edit_page_has_a_mark_attendance_button(self):
        klass = LiveClass.objects.create(title="Edit me", starts_at=timezone.now() + timedelta(days=1), zoom_url="https://zoom.us/j/4")
        res = self.client.get(f"/admin/live/liveclass/{klass.pk}/change/")
        self.assertContains(res, "Mark attendance")

    def test_members_can_be_filtered_by_plan_and_pro_shows_as_a_label(self):
        pro = make_member("pro@example.com", "Pro Person", pro=True)
        free = make_member("free@example.com", "Free Person")
        pro_list = self.client.get("/admin/accounts/user/?plan=pro")
        emails = [u.email for u in pro_list.context["cl"].result_list]
        self.assertEqual(emails, [pro.email])
        free_emails = [u.email for u in self.client.get("/admin/accounts/user/?plan=free").context["cl"].result_list]
        self.assertIn(free.email, free_emails)
        self.assertNotIn(pro.email, free_emails)
        self.assertContains(self.client.get("/admin/accounts/user/"), ">PRO<")

    def test_only_the_open_attendance_page_is_highlighted_in_the_sidebar(self):
        def active(path):
            res = self.client.get(path)
            return {i["title"] for g in res.context["sidebar_navigation"] for i in g["items"] if i.get("active")}
        self.assertEqual(active("/admin/activity/dailyattendance/grid/") & {"Attendance", "Attendance records"}, {"Attendance"})
        self.assertEqual(active("/admin/activity/dailyattendance/") & {"Attendance", "Attendance records"}, {"Attendance records"})


HUB = "/admin/activity/emailsettings/"


@override_settings(STORAGES=PLAIN_STATIC)
class EmailHubSendTests(TestCase):
    def setUp(self):
        from django.core import mail
        self.mail = mail
        EmailSettings.objects.update_or_create(pk=1, defaults={"bulk_enabled": True})
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)
        self.quiet_free = make_member("quiet@example.com", "Quiet Free", joined_days_ago=20)
        self.quiet_pro = make_member("qpro@example.com", "Quiet Pro", joined_days_ago=20, pro=True)
        self.active = make_member("active@example.com", "Active One", joined_days_ago=20)
        for user in (self.quiet_free, self.quiet_pro, self.active):
            User.objects.filter(pk=user.pk).update(email_verified=True)
        DailyAttendance.objects.create(user=self.active, day=timezone.localdate(), status="present")
        DailyAttendance.objects.create(user=self.quiet_free, day=timezone.localdate() - timedelta(days=10), status="present")

    def names(self, plan="all", days=7):
        return sorted(self.client.get(f"{HUB}?plan={plan}&days={days}").context["names"])

    def post(self, action, **extra):
        data = {"plan": "all", "days": "7", "action": action, "subject": "Miss you", "message": "Hi {name}, come back soon."}
        data.update(extra)
        return self.client.post(HUB, data)

    def test_only_quiet_verified_non_staff_members_are_counted_and_the_plan_filter_works(self):
        self.assertEqual(self.names("all"), ["Quiet Free", "Quiet Pro"])  # not the active one, not the admin
        self.assertEqual(self.names("pro"), ["Quiet Pro"])
        self.assertEqual(self.names("free"), ["Quiet Free"])
        self.assertEqual(self.names("all", days=14), ["Quiet Pro"])  # Quiet Free was last seen 10 days ago
        User.objects.filter(pk=self.quiet_pro.pk).update(email_verified=False)
        res = self.client.get(f"{HUB}?plan=all&days=7")
        self.assertEqual((res.context["total"], res.context["skipped"]), (1, 1))

    def test_sending_mails_each_member_separately_with_their_first_name_and_logs_it(self):
        res = self.post("bulk_send")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(len(self.mail.outbox), 2)
        self.assertTrue(all(len(m.to) == 1 for m in self.mail.outbox))
        by_to = {m.to[0]: m.body for m in self.mail.outbox}
        self.assertIn("Hi Quiet, come back soon.", by_to["quiet@example.com"])
        log = OutreachLog.objects.get()
        self.assertEqual((log.sent, log.failed, log.sent_by), (2, 0, self.boss))

    def test_a_test_goes_only_to_the_admin_and_keeps_the_typed_words_and_empty_messages_send_nothing(self):
        res = self.post("bulk_test", subject="S", message="My own words")
        self.assertEqual([m.to for m in self.mail.outbox], [["boss@example.com"]])
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "My own words")  # not wiped
        self.mail.outbox.clear()
        self.post("bulk_send", subject="", message="")
        self.assertEqual(self.mail.outbox, [])

    def test_one_failed_address_does_not_stop_the_rest(self):
        from unittest import mock
        real = __import__("django.core.mail", fromlist=["EmailMessage"]).EmailMessage.send
        calls = {"n": 0}

        def flaky(self_, *a, **k):
            calls["n"] += 1
            if calls["n"] == 1:
                raise OSError("down")
            return real(self_, *a, **k)
        with mock.patch("activity.outreach.EmailMessage.send", flaky):
            self.post("bulk_send", subject="S", message="M")
        log = OutreachLog.objects.get()
        self.assertEqual((log.sent, log.failed), (1, 1))

    def test_a_member_cannot_open_the_page_and_an_old_link_goes_to_the_overview(self):
        res = self.client.get("/admin/activity/dailyattendance/reach-out/")
        self.assertEqual(res.status_code, 302)
        self.assertTrue(res["Location"].endswith(HUB))
        self.client.force_login(self.active)
        self.assertEqual(self.client.get(HUB).status_code, 302)


@override_settings(STORAGES=PLAIN_STATIC)
class BulkSwitchTests(TestCase):
    def setUp(self):
        from django.core import mail
        self.mail = mail
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)
        quiet = make_member("quiet@example.com", "Quiet One", joined_days_ago=20)
        User.objects.filter(pk=quiet.pk).update(email_verified=True)

    def send(self, action="bulk_send"):
        return self.client.post(HUB, {"plan": "all", "days": "7", "action": action, "subject": "S", "message": "M"})

    def test_bulk_sending_is_off_until_the_admin_switches_it_on(self):
        self.assertFalse(EmailSettings.load().bulk_enabled)
        self.send()
        self.assertEqual(self.mail.outbox, [])
        self.assertEqual(OutreachLog.objects.count(), 0)
        self.send("bulk_test")  # a test to yourself is always allowed
        self.assertEqual([m.to for m in self.mail.outbox], [["boss@example.com"]])
        self.mail.outbox.clear()
        self.client.post(HUB, {"action": "toggle_bulk", "on": "1", "plan": "all", "days": "7"})
        self.assertTrue(EmailSettings.load().bulk_enabled)
        self.send()
        self.assertEqual([m.to for m in self.mail.outbox], [["quiet@example.com"]])
        self.client.post(HUB, {"action": "toggle_bulk", "on": "0", "plan": "all", "days": "7"})
        self.assertFalse(EmailSettings.load().bulk_enabled)


@override_settings(STORAGES=PLAIN_STATIC, SITE_URL="https://praana.example.com", CRON_SECRET="s3cret")
class RecurringEmailTests(TestCase):
    def setUp(self):
        from django.core import mail
        self.mail = mail
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.free = make_member("free@example.com", "Free Person")
        self.pro = make_member("pro@example.com", "Pro Person", pro=True)
        self.out = make_member("out@example.com", "Opted Out")
        self.unverified = make_member("unv@example.com", "Unverified")
        for u in (self.free, self.pro, self.out):
            User.objects.filter(pk=u.pk).update(email_verified=True)
        UserSettings.objects.update_or_create(user=self.out, defaults={"promo_emails": False})

    def turn_on(self, **extra):
        row = EmailSettings.load()
        row.recurring_enabled = True
        for k, v in extra.items():
            setattr(row, k, v)
        row.schedule_next()
        row.save()
        return row

    def test_it_goes_to_free_verified_members_who_have_not_unsubscribed_and_nobody_else(self):
        row = self.turn_on()
        EmailSettings.objects.filter(pk=1).update(recurring_next_at=timezone.now() - timedelta(minutes=1))
        result = outreach.run_recurring()
        self.assertEqual(result.sent, 1)
        self.assertEqual([m.to for m in self.mail.outbox], [["free@example.com"]])
        self.assertIn("Hi Free,", self.mail.outbox[0].body)
        self.assertIn("/email/unsubscribe/", self.mail.outbox[0].body)

    def test_nothing_is_sent_when_off_or_not_yet_due(self):
        self.assertIsNone(outreach.run_recurring())  # switched off
        self.turn_on()
        self.assertIsNone(outreach.run_recurring())  # on, but the first send time is still ahead
        self.assertEqual(self.mail.outbox, [])
        self.assertIsNotNone(outreach.run_recurring(force=True))  # "send now" ignores the clock

    def test_after_a_run_the_next_send_is_every_n_days_later_at_the_chosen_time(self):
        self.turn_on(recurring_every_days=3, recurring_time="09:30")
        EmailSettings.objects.filter(pk=1).update(recurring_next_at=timezone.now() - timedelta(minutes=1))
        outreach.run_recurring()
        row = EmailSettings.load()
        local = timezone.localtime(row.recurring_next_at)
        self.assertEqual((local.hour, local.minute), (9, 30))
        self.assertEqual((local.date() - timezone.localdate()).days, 3)
        self.assertIsNotNone(row.recurring_last_at)
        self.assertIsNone(outreach.run_recurring())  # not due again straight away

    def test_switching_on_never_fires_at_once_and_switching_off_clears_the_schedule(self):
        row = self.turn_on()
        self.assertGreater(row.recurring_next_at, timezone.now())
        row.recurring_enabled = False
        row.schedule_next()
        self.assertIsNone(row.recurring_next_at)

    def test_unsubscribe_link_turns_promos_off_and_a_bad_link_does_nothing(self):
        url = outreach.unsubscribe_url(self.free).replace("https://praana.example.com", "")
        res = self.client.get(url)
        self.assertContains(res, "You are unsubscribed")
        self.assertFalse(UserSettings.objects.get(user=self.free).promo_emails)
        self.assertEqual(self.client.get("/email/unsubscribe/not-a-real-token/").status_code, 404)

    def test_the_scheduler_trigger_needs_the_secret(self):
        self.turn_on()
        EmailSettings.objects.filter(pk=1).update(recurring_next_at=timezone.now() - timedelta(minutes=1))
        url = "/api/v1/internal/run-recurring-email/"
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(self.client.post(url, HTTP_X_CRON_SECRET="wrong").status_code, 403)
        self.assertEqual(self.mail.outbox, [])
        res = self.client.post(url, HTTP_X_CRON_SECRET="s3cret")
        self.assertEqual(res.json(), {"sent": 1, "failed": 0, "ran": True, "class_links": 0, "class_link_emails": 0})
        with override_settings(CRON_SECRET=""):
            self.assertEqual(self.client.post(url, HTTP_X_CRON_SECRET="").status_code, 403)

    def test_the_settings_page_saves_the_schedule_and_send_now_needs_the_switch_on(self):
        self.client.force_login(self.boss)
        page = self.client.get("/admin/activity/emailsettings/", follow=True)
        self.assertContains(page, "Automatic upgrade email")
        self.client.get("/admin/activity/emailsettings/1/change/send-now/", follow=True)
        self.assertEqual(self.mail.outbox, [])  # switch is off, so nothing goes out
        self.client.post("/admin/activity/emailsettings/1/change/", {
            "bulk_enabled": "on", "recurring_enabled": "on", "recurring_subject": "Go Pro", "recurring_message": "Hi {name}",
            "recurring_every_days": "5", "recurring_time": "08:15:00",
            "smtp_host": "smtp.gmail.com", "smtp_port": "587", "smtp_security": "starttls", "smtp_from_name": "Praana"})
        row = EmailSettings.load()
        self.assertTrue(row.bulk_enabled and row.recurring_enabled)
        self.assertEqual(row.recurring_every_days, 5)
        self.assertIsNotNone(row.recurring_next_at)
        self.client.get("/admin/activity/emailsettings/1/change/send-now/", follow=True)
        self.assertEqual([m.to for m in self.mail.outbox], [["free@example.com"]])


GMAIL_PW = "abcdefghijklmnop"


class CryptoTests(TestCase):
    def test_round_trip_and_the_stored_value_is_not_the_password(self):
        from core.crypto import decrypt, encrypt
        token = encrypt(GMAIL_PW)
        self.assertNotIn(GMAIL_PW, token)
        self.assertEqual(decrypt(token), GMAIL_PW)
        self.assertNotEqual(encrypt(GMAIL_PW), token)  # a fresh random IV each time

    def test_a_tampered_or_foreign_value_is_refused_not_misread(self):
        from core.crypto import decrypt, encrypt
        token = encrypt(GMAIL_PW)
        self.assertIsNone(decrypt(token[:-4] + "AAAA"))
        self.assertIsNone(decrypt(""))
        self.assertIsNone(decrypt("not-a-token"))
        with override_settings(SECRET_KEY="a-completely-different-key-for-this-check-1234567890"):
            self.assertIsNone(decrypt(token))  # changing the key makes old secrets unreadable

    def test_a_dedicated_key_is_used_when_set(self):
        from cryptography.fernet import Fernet
        from core.crypto import decrypt, encrypt
        with override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode()):
            token = encrypt("secret")
            self.assertEqual(decrypt(token), "secret")
        self.assertIsNone(decrypt(token))


@override_settings(STORAGES=PLAIN_STATIC)
class SmtpSettingsTests(TestCase):
    URL = "/admin/activity/emailsettings/1/change/"

    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)
        EmailSettings.load()

    def post(self, **over):
        data = {"bulk_enabled": "", "recurring_subject": "S", "recurring_message": "M", "recurring_every_days": "7",
                "recurring_time": "10:00:00", "smtp_host": "smtp.gmail.com", "smtp_port": "587", "smtp_security": "starttls",
                "smtp_username": "me@gmail.com", "smtp_from_name": "Praana", "smtp_password": GMAIL_PW}
        data.update(over)
        data = {k: v for k, v in data.items() if v is not None}
        return self.client.post(self.URL, data)

    def errors(self, res):
        return res.context["adminform"].form.errors if res.status_code == 200 else {}

    def test_saving_encrypts_the_password_and_never_shows_it_again(self):
        res = self.post(smtp_enabled="on", smtp_password="abcd efgh ijkl mnop")  # Google shows it in groups with spaces
        self.assertEqual(res.status_code, 302)
        row = EmailSettings.load()
        self.assertTrue(row.smtp_enabled)
        self.assertEqual(row.smtp_password, GMAIL_PW)
        self.assertNotIn(GMAIL_PW, row.smtp_password_encrypted)
        page = self.client.get(self.URL)
        self.assertNotContains(page, GMAIL_PW)
        self.assertNotContains(page, row.smtp_password_encrypted)
        self.assertContains(page, "A password is saved")

    def test_a_blank_password_keeps_the_saved_one_and_remove_clears_it(self):
        self.post(smtp_enabled="on")
        self.post(smtp_enabled="on", smtp_password="", smtp_from_name="Praana Team")
        self.assertEqual(EmailSettings.load().smtp_password, GMAIL_PW)
        res = self.post(smtp_enabled="on", smtp_password="", clear_smtp_password="on")
        self.assertIn("smtp_password", self.errors(res))  # cannot be on with no password
        self.post(smtp_password="", clear_smtp_password="on")
        self.assertEqual(EmailSettings.load().smtp_password_encrypted, "")

    def test_each_kind_of_bad_input_is_refused_with_a_reason(self):
        cases = [
            ({"smtp_password": "my-normal-gmail-password"}, "smtp_password"),   # not a 16-letter app password
            ({"smtp_password": "abcdefghijklmno"}, "smtp_password"),            # 15 letters
            ({"smtp_host": "http://smtp.gmail.com"}, "smtp_host"),
            ({"smtp_host": "smtp gmail com"}, "smtp_host"),
            ({"smtp_port": "0"}, "smtp_port"),
            ({"smtp_port": "70000"}, "smtp_port"),
            ({"smtp_security": "ssl"}, "smtp_port"),                            # SSL on 587
            ({"smtp_port": "465"}, "smtp_security"),                            # TLS on 465
            ({"smtp_enabled": "on", "smtp_username": ""}, "smtp_username"),
            ({"smtp_username": "not-an-email"}, "smtp_username"),
            ({"smtp_from_name": "Evil\r\nBcc: x@y.z"}, "smtp_from_name"),
            ({"smtp_enabled": "on", "smtp_password": ""}, "smtp_password"),     # on with nothing saved
        ]
        for over, field in cases:
            res = self.post(**over)
            self.assertEqual(res.status_code, 200, over)
            self.assertIn(field, self.errors(res), over)
        self.assertEqual(EmailSettings.load().smtp_password_encrypted, "")  # nothing was saved by a refused form

    def test_other_providers_are_not_forced_into_the_gmail_password_shape(self):
        res = self.post(smtp_host="smtp.zoho.com", smtp_password="A-Long_Pass#word9", smtp_enabled="on")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(EmailSettings.load().smtp_password, "A-Long_Pass#word9")

    def test_only_a_superuser_can_open_or_change_it(self):
        staff = User.objects.create_user("staff@example.com", PASSWORD, name="Staff", is_staff=True)
        self.client.force_login(staff)
        self.assertIn(self.client.get(self.URL).status_code, (302, 403))
        self.client.post(self.URL, {"smtp_password": GMAIL_PW})
        self.assertEqual(EmailSettings.load().smtp_password_encrypted, "")

    def test_connection_test_gives_plain_messages_and_never_sends_mail(self):
        import smtplib
        from unittest import mock
        self.post(smtp_enabled="on")
        url = self.URL + "send-test-placeholder"
        test_url = "/admin/activity/emailsettings/1/change/test-smtp/"
        with mock.patch("activity.outreach.smtplib.SMTP") as smtp:
            smtp.return_value.login.side_effect = smtplib.SMTPAuthenticationError(535, b"bad")
            res = self.client.get(test_url, follow=True)
        self.assertContains(res, "refused the sign-in")
        with mock.patch("activity.outreach.smtplib.SMTP") as smtp:
            res = self.client.get(test_url, follow=True)
            smtp.return_value.login.assert_called_once_with("me@gmail.com", GMAIL_PW)
            smtp.return_value.sendmail.assert_not_called()
        self.assertContains(res, "Nothing was sent")
        with mock.patch("activity.outreach.smtplib.SMTP", side_effect=TimeoutError()):
            self.assertContains(self.client.get(test_url, follow=True), "Could not reach")

    def test_the_site_uses_the_admin_smtp_account_only_when_it_is_on_and_complete(self):
        from django.core.mail import EmailMessage
        from django.core.mail.backends.locmem import EmailBackend as Locmem
        from django.core.mail.backends.smtp import EmailBackend as Smtp
        from unittest import mock
        from core.mail_backend import AdminConfigurableBackend

        with override_settings(FALLBACK_EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
            self.assertIsInstance(AdminConfigurableBackend().inner, Locmem)  # nothing saved
            self.post()  # saved but switched off
            self.assertIsInstance(AdminConfigurableBackend().inner, Locmem)
            self.post(smtp_enabled="on")
            backend = AdminConfigurableBackend()
            self.assertIsInstance(backend.inner, Smtp)
            self.assertEqual((backend.inner.host, backend.inner.port, backend.inner.username, backend.inner.password, backend.inner.use_tls),
                             ("smtp.gmail.com", 587, "me@gmail.com", GMAIL_PW, True))
            msg = EmailMessage("S", "B", settings_default_from(), ["x@example.com"])
            with mock.patch.object(Smtp, "send_messages", return_value=1) as send:
                backend.send_messages([msg])
            self.assertEqual(msg.from_email, "Praana <me@gmail.com>")  # Gmail only sends as the signed-in account
            send.assert_called_once()
            # the key changes: the saved password cannot be read, so fall back safely instead of failing every email
            with override_settings(SECRET_KEY="another-secret-key-that-is-long-enough-1234567890-xyz"):
                self.assertIsInstance(AdminConfigurableBackend().inner, Locmem)


def settings_default_from():
    from django.conf import settings
    return settings.DEFAULT_FROM_EMAIL


@override_settings(STORAGES=PLAIN_STATIC)
class EmailHubRecurringTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD, name="Boss")
        self.client.force_login(self.boss)

    def save(self, **over):
        data = {"action": "save_recurring", "r_subject": "Go Pro", "r_message": "Hi {name}", "r_every": "7", "r_weekday": "0", "r_time": "08:15"}
        data.update(over)
        return self.client.post(HUB, data)

    def test_the_hub_shows_the_three_steps(self):
        page = self.client.get(HUB)
        for text in ("Connect your email", "Send a message", "Automatic upgrade email", "Recently sent"):
            self.assertContains(page, text)

    def test_saving_a_weekly_schedule_picks_that_weekday_and_time(self):
        self.save()
        row = EmailSettings.load()
        self.assertEqual((row.recurring_every_days, row.recurring_weekday, str(row.recurring_time)), (7, 0, "08:15:00"))
        self.client.post(HUB, {"action": "toggle_recurring", "on": "1"})
        row = EmailSettings.load()
        local = timezone.localtime(row.recurring_next_at)
        self.assertEqual((local.weekday(), local.hour, local.minute), (0, 8, 15))  # a Monday at 08:15
        self.assertGreater(row.recurring_next_at, timezone.now())

    def test_the_weekday_is_ignored_for_options_that_are_not_whole_weeks(self):
        self.save(r_every="3", r_weekday="2")
        self.assertIsNone(EmailSettings.load().recurring_weekday)

    def test_bad_values_are_refused_and_nothing_changes(self):
        before = EmailSettings.load().recurring_subject
        for bad in ({"r_every": "5"}, {"r_every": "x"}, {"r_time": "25:99"}, {"r_weekday": "9"}, {"r_subject": ""}, {"r_message": ""}):
            self.save(**bad)
        self.assertEqual(EmailSettings.load().recurring_subject, before)
        self.assertEqual(EmailSettings.load().recurring_every_days, 7)

    def test_connection_test_needs_saved_details_and_the_overview_never_shows_the_password(self):
        res = self.client.post(HUB, {"action": "test_connection"}, follow=True)
        self.assertContains(res, "Save your Gmail address")
        row = EmailSettings.load()
        row.smtp_username, row.smtp_enabled = "me@gmail.com", True
        row.set_smtp_password(GMAIL_PW)
        row.save()
        page = self.client.get(HUB)
        self.assertContains(page, "Connected")
        self.assertContains(page, "me@gmail.com")
        self.assertNotContains(page, GMAIL_PW)
        self.assertNotContains(page, row.smtp_password_encrypted)
