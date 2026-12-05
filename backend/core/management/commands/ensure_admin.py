"""
Create the first admin login from environment variables, for a server where nobody can open a shell (Render's free plan).

    ADMIN_EMAIL=you@example.com ADMIN_PASSWORD=a-long-password ADMIN_NAME="Your name" python manage.py ensure_admin

Safe on every deploy: if the account already exists its password is never touched (change it in the admin, then
delete ADMIN_PASSWORD from the environment). With no ADMIN_EMAIL / ADMIN_PASSWORD it does nothing.
"""
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand

from accounts.models import UserSettings


class Command(BaseCommand):
    help = "Create the first admin account from ADMIN_EMAIL, ADMIN_PASSWORD and ADMIN_NAME if it does not exist yet."

    def handle(self, *args, **options):
        User = get_user_model()
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")
        name = os.environ.get("ADMIN_NAME", "").strip() or "Admin"
        if not email or not password:
            self.stdout.write("ADMIN_EMAIL or ADMIN_PASSWORD is not set; no admin created.")
            return

        user = User.objects.filter(email__iexact=email).first()
        if user:
            changed = not (user.is_staff and user.is_superuser and user.is_active)
            user.is_staff = user.is_superuser = user.is_active = True
            user.save(update_fields=["is_staff", "is_superuser", "is_active"])
            self.stdout.write("That admin already exists" + (" (access restored)." if changed else ". Its password was not changed."))
            return

        try:
            validate_password(password)
        except ValidationError as exc:
            self.stderr.write("The admin password is too weak, so no admin was created: " + " ".join(exc.messages))
            return
        user = User.objects.create_superuser(email=email, password=password, name=name)
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        UserSettings.objects.get_or_create(user=user)
        self.stdout.write(self.style.SUCCESS("Admin created."))
