from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from catalog.models import Asana, Video
from live.models import LiveClass
from plans.models import Plan


def run(command, *args, env=None):
    out, err = StringIO(), StringIO()
    with mock.patch.dict("os.environ", env or {}, clear=False):
        call_command(command, *args, stdout=out, stderr=err)
    return out.getvalue(), err.getvalue()


class ContentOnlySeedTests(TestCase):
    def test_loads_the_content_but_no_demo_members_teachers_classes_or_photos(self):
        out, _ = run("seed_demo", "--content-only")
        self.assertIn("Content loaded", out)
        self.assertEqual(Plan.objects.count(), 3)
        self.assertEqual(Asana.objects.count(), 10)
        self.assertTrue(Video.objects.exists())
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(LiveClass.objects.count(), 0)

    def test_a_second_run_never_overwrites_what_the_admin_edited(self):
        run("seed_demo", "--content-only")
        Plan.objects.filter(code="monthly").update(price=149)
        out, _ = run("seed_demo", "--content-only")
        self.assertIn("already loaded", out)
        self.assertEqual(int(Plan.objects.get(code="monthly").price), 149)


class EnsureAdminTests(TestCase):
    ENV = {"ADMIN_EMAIL": "Owner@Example.com", "ADMIN_PASSWORD": "Lotus-Flow-Strong-2026", "ADMIN_NAME": "Owner"}

    def test_without_the_variables_nothing_happens(self):
        with mock.patch.dict("os.environ", {"ADMIN_EMAIL": "", "ADMIN_PASSWORD": ""}):
            out, _ = run("ensure_admin")
        self.assertIn("no admin created", out)
        self.assertEqual(User.objects.count(), 0)

    def test_creates_a_verified_superuser(self):
        run("ensure_admin", env=self.ENV)
        user = User.objects.get(email="owner@example.com")
        self.assertTrue(user.is_superuser and user.is_staff and user.email_verified)
        self.assertTrue(user.check_password("Lotus-Flow-Strong-2026"))
        self.assertEqual(user.name, "Owner")

    def test_running_again_keeps_the_existing_password(self):
        run("ensure_admin", env=self.ENV)
        User.objects.get(email="owner@example.com").set_password("changed-in-admin-9")
        user = User.objects.get(email="owner@example.com")
        user.set_password("changed-in-admin-9")
        user.save()
        out, _ = run("ensure_admin", env=self.ENV)
        self.assertIn("password was not changed", out)
        self.assertTrue(User.objects.get(email="owner@example.com").check_password("changed-in-admin-9"))
        self.assertEqual(User.objects.count(), 1)

    def test_a_weak_password_creates_nothing_and_does_not_crash(self):
        _, err = run("ensure_admin", env={**self.ENV, "ADMIN_PASSWORD": "12345678"})
        self.assertIn("too weak", err)
        self.assertEqual(User.objects.count(), 0)
