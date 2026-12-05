from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.legal_views import LEGAL

from .models import Faq, SupportRequest
from .serializers import FaqSerializer, NewSupportRequestSerializer, SupportRequestSerializer

MAX_PER_HOUR = 5


class FaqListView(APIView):
    """GET /support/faqs/  ->  the questions on the Help screen, plus the support email."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"data": FaqSerializer(Faq.objects.filter(is_active=True), many=True).data,
                         "meta": {"support_email": LEGAL["support_email"]}})


class SupportRequestView(APIView):
    """
    GET /support/requests/   ->  this member's messages and our replies
    POST /support/requests/  {topic, message}  ->  send us a message
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = request.user.support_requests.all()[:50]
        return Response({"data": SupportRequestSerializer(rows, many=True).data})

    def post(self, request):
        form = NewSupportRequestSerializer(data=request.data)
        form.is_valid(raise_exception=True)

        recent = request.user.support_requests.filter(created_at__gte=timezone.now() - timedelta(hours=1)).count()
        if recent >= MAX_PER_HOUR:
            return Response({"error": "too_many", "message": "You have sent a lot of messages. Please wait a little, then try again."},
                            status=status.HTTP_429_TOO_MANY_REQUESTS)

        item = SupportRequest.objects.create(user=request.user, **form.validated_data)
        self.tell_the_team(item)
        return Response({"data": SupportRequestSerializer(item).data}, status=status.HTTP_201_CREATED)

    @staticmethod
    def tell_the_team(item):
        """Email the support inbox. The message is already saved, so a mail problem never loses it."""
        user = item.user
        body = (f"{item.reference}  |  {item.get_topic_display()}\n"
                f"From: {user.name} <{user.email}>  (member #{user.pk})\n\n{item.message}\n\n"
                f"Reply from the admin panel (Support requests) or by email.")
        try:
            EmailMessage(subject=f"[Praana support] {item.reference}: {item.get_topic_display()}", body=body,
                         from_email=settings.DEFAULT_FROM_EMAIL, to=[LEGAL["support_email"]], reply_to=[user.email]).send()
        except Exception:  # noqa: BLE001 - the member's message is saved either way
            pass
