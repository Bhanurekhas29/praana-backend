from django.test import TestCase

from .legal_views import LEGAL


class LegalPageTests(TestCase):
    def test_pages_open_without_logging_in(self):
        for path in ("/privacy/", "/terms/", "/delete-account/"):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_every_section_of_the_app_text_is_on_the_page(self):
        for path, key in (("/privacy/", "privacy"), ("/terms/", "terms")):
            html = self.client.get(path).content.decode()
            for section in LEGAL[key]["sections"]:
                self.assertIn(section["title"].replace("&", "&amp;"), html)
            self.assertIn(LEGAL[key]["title"].replace("&", "&amp;"), html)

    def test_bullets_become_lists(self):
        html = self.client.get("/privacy/").content.decode()
        self.assertIn("<ul>", html)
        self.assertNotIn("- Your name", html)  # the "- " marker is not shown

    def test_pages_link_to_each_other_and_to_deletion(self):
        privacy = self.client.get("/privacy/").content.decode()
        self.assertIn('href="/terms/"', privacy)
        self.assertIn('href="/delete-account/"', privacy)
        self.assertIn('href="/privacy/"', self.client.get("/terms/").content.decode())

    def test_delete_page_has_steps_and_a_working_email_request(self):
        html = self.client.get("/delete-account/").content.decode()
        self.assertIn("Delete account", html)
        self.assertIn("Profile", html)
        self.assertIn("mailto:" + LEGAL["support_email"], html)
        self.assertIn("What we may keep", html)

    def test_text_is_not_injected_as_html(self):
        # the pages escape the text, so angle brackets in the legal copy can never become markup
        html = self.client.get("/terms/").content.decode()
        self.assertNotIn("<script", html.split("</style>")[1])
