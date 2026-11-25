from datetime import date, datetime, time, timedelta

from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.access import require_unlocked
from core.models import Access

from .models import LiveClass
from .serializers import LiveClassSerializer

MAX_DAYS = 31


def parse_day(value, name):
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError({name: "Use the format YYYY-MM-DD, for example 2026-12-05."})


class LiveClassListView(APIView):
    """
    GET /live-classes/?from=2026-12-01&to=2026-12-07

    Days are Indian days (IST), and both ends are included. With no dates it returns today and the next 6 days,
    which is the 7-day strip on the Live screen. Each class carries its own Zoom link (unless it is locked).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.localdate()
        first = parse_day(request.query_params["from"], "from") if request.query_params.get("from") else today
        last = parse_day(request.query_params["to"], "to") if request.query_params.get("to") else first + timedelta(days=6)
        if last < first:
            raise ValidationError({"to": "'to' must be the same day as 'from' or later."})
        if (last - first).days >= MAX_DAYS:
            raise ValidationError({"to": f"Ask for at most {MAX_DAYS} days at a time."})

        start = timezone.make_aware(datetime.combine(first, time.min))
        end = timezone.make_aware(datetime.combine(last + timedelta(days=1), time.min))
        classes = LiveClass.objects.filter(starts_at__gte=start, starts_at__lt=end).select_related("instructor")
        data = LiveClassSerializer(classes, many=True, context={"request": request}).data
        return Response({
            "data": data,
            "meta": {
                "from": first.isoformat(), "to": last.isoformat(), "total": len(data),
                "free": sum(1 for c in data if c["access"] == Access.FREE),
            },
        })


class LiveClassDetailView(generics.RetrieveAPIView):
    """GET /live-classes/{id}/  ->  one class. 403 pro_required if it is locked."""
    permission_classes = [IsAuthenticated]
    serializer_class = LiveClassSerializer
    queryset = LiveClass.objects.select_related("instructor")

    def retrieve(self, request, *args, **kwargs):
        live_class = self.get_object()
        require_unlocked(live_class, request)
        return Response(self.get_serializer(live_class).data)
