from django.core.management.base import BaseCommand

from activity import outreach
from live import class_email


class Command(BaseCommand):
    help = "Send the recurring upgrade email and the Zoom link emails if they are switched on and due. Run this every 15 minutes or so."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Send now even if it is not due yet (the on/off switch still applies).")

    def handle(self, *args, **options):
        result = outreach.run_recurring(force=options["force"])
        if result is None:
            self.stdout.write("Upgrade email: nothing to send (switched off or not due yet).")
        else:
            self.stdout.write(f"Upgrade email: sent {result.sent}, failed {result.failed}.")
        links = class_email.run_class_reminders()
        self.stdout.write(f"Zoom links: {len(links)} class(es), {sum(r.sent for r in links)} email(s).")
