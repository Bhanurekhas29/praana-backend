"""
The email backend the whole site uses. If an admin has switched on and filled in SMTP (for example Gmail)
under Email settings, every email (password resets, verification codes, support, promotions) goes through it.
Otherwise it uses the server's own setting (Brevo, or the terminal in development).
"""
import logging
from email.utils import formataddr

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.backends.smtp import EmailBackend as SmtpBackend
from django.utils.module_loading import import_string

log = logging.getLogger(__name__)


class AdminConfigurableBackend(BaseEmailBackend):
    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        self._kwargs = kwargs
        self._inner = None
        self._from_header = None

    def _choose(self):
        row = None
        try:
            from activity.models import EmailSettings
            row = EmailSettings.objects.filter(pk=1).first()
        except Exception:  # before the table exists (first migrate), or the database is down
            log.debug("Could not read the email settings; using the server default", exc_info=True)
        if row is not None and row.smtp_ready:
            self._from_header = formataddr((row.smtp_from_name, row.smtp_username))  # Gmail only sends as the signed-in account
            return SmtpBackend(host=row.smtp_host, port=row.smtp_port, username=row.smtp_username, password=row.smtp_password,
                               use_tls=row.smtp_security == "starttls", use_ssl=row.smtp_security == "ssl",
                               timeout=20, fail_silently=self.fail_silently)
        return import_string(settings.FALLBACK_EMAIL_BACKEND)(fail_silently=self.fail_silently, **self._kwargs)

    @property
    def inner(self):
        if self._inner is None:
            self._inner = self._choose()
        return self._inner

    def open(self):
        return self.inner.open()

    def close(self):
        if self._inner is not None:
            self._inner.close()

    def send_messages(self, email_messages):
        inner = self.inner
        if self._from_header:
            for message in email_messages:
                if message.from_email == settings.DEFAULT_FROM_EMAIL:
                    message.from_email = self._from_header
        return inner.send_messages(email_messages)
