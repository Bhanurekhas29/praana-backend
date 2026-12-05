from django.core import mail
from rest_framework.test import APITestCase

from accounts.models import User

from .models import Faq, SupportRequest

BASE = "/api/v1"


def member(email="a@example.com"):
    return User.objects.create_user(email=email, password="Lotus-Flow-2026", name="Asha", email_verified=True)


class SupportTests(APITestCase):
    def sign_in(self, user=None):
        user = user or member()
        self.client.force_authenticate(user)
        return user

    def test_faqs_are_public_and_only_active_ones_show(self):
        Faq.objects.create(question="Shown?", answer="Yes", sort_order=1)
        Faq.objects.create(question="Hidden?", answer="No", is_active=False)
        res = self.client.get(f"{BASE}/support/faqs/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([f["question"] for f in res.data["data"]], ["Shown?"])
        self.assertIn("@", res.data["meta"]["support_email"])

    def test_sending_a_message_saves_it_and_emails_the_team(self):
        user = self.sign_in()
        res = self.client.post(f"{BASE}/support/requests/", {"topic": "payment", "message": "I paid but have no plan."})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["data"]["status"], "open")
        self.assertTrue(res.data["data"]["reference"].startswith("PRA-"))
        self.assertEqual(SupportRequest.objects.get().user, user)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, [user.email])

    def test_message_must_be_real(self):
        self.sign_in()
        for bad in ({"topic": "payment", "message": "hi"}, {"topic": "nope", "message": "A proper long message"}, {"message": "A proper long message"}):
            self.assertEqual(self.client.post(f"{BASE}/support/requests/", bad).status_code, 400, bad)

    def test_logged_out_cannot_send_or_read(self):
        self.assertEqual(self.client.post(f"{BASE}/support/requests/", {"topic": "bug", "message": "Something broke here"}).status_code, 401)
        self.assertEqual(self.client.get(f"{BASE}/support/requests/").status_code, 401)

    def test_a_member_only_sees_their_own_messages_and_the_reply(self):
        mine = self.sign_in()
        other = member("b@example.com")
        SupportRequest.objects.create(user=other, topic="bug", message="Someone else's message")
        SupportRequest.objects.create(user=mine, topic="bug", message="My message here", reply="Fixed it.", status="answered")
        data = self.client.get(f"{BASE}/support/requests/").data["data"]
        self.assertEqual([m["message"] for m in data], ["My message here"])
        self.assertEqual(data[0]["reply"], "Fixed it.")

    def test_too_many_messages_in_an_hour_are_refused(self):
        self.sign_in()
        for _ in range(5):
            self.assertEqual(self.client.post(f"{BASE}/support/requests/", {"topic": "bug", "message": "Another message please"}).status_code, 201)
        res = self.client.post(f"{BASE}/support/requests/", {"topic": "bug", "message": "Another message please"})
        self.assertEqual(res.status_code, 429)
        self.assertEqual(res.data["error"], "too_many")

    def test_a_mail_failure_does_not_lose_the_message(self):
        from unittest import mock
        self.sign_in()
        with mock.patch("support.views.EmailMessage.send", side_effect=OSError("smtp down")):
            res = self.client.post(f"{BASE}/support/requests/", {"topic": "other", "message": "Please still save me"})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(SupportRequest.objects.count(), 1)
