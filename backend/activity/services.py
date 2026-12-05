"""
Numbers on the Profile and Home screens, worked out from PracticeLog (nothing is stored twice).
All days are Indian days (IST), because that is where the members practise.
"""
from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from .models import Badge, DailyAttendance, PracticeLog, UserBadge

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
ONE_DAY = timedelta(days=1)


def streaks(days, today):
    """
    current  = days in a row, counting back from today. If today is not practised yet,
               yesterday still counts, so a streak is not lost until a whole day is missed.
    longest  = the best run of days in a row, ever.
    """
    day = today if today in days else today - ONE_DAY
    current = 0
    while day in days:
        current += 1
        day -= ONE_DAY

    longest = run = 0
    previous = None
    for d in sorted(days):
        run = run + 1 if previous is not None and d - previous == ONE_DAY else 1
        longest = max(longest, run)
        previous = d
    return current, longest


def mark_present(user, today=None):
    """Called when a member signs in or opens the app: today counts as present.
    An admin's choice for today (even absent) is never overwritten."""
    today = today or timezone.localdate()
    DailyAttendance.objects.get_or_create(user=user, day=today, defaults={"status": "present", "source": "login"})


def day_status(day, today, joined, recorded, minutes):
    """
    present / absent / pending (today, not signed in yet) / upcoming (future) / none (before joining).
    recorded = the saved status for that day, or None. A past day with no row is present only if the
    member practised that day (older data), otherwise absent.
    """
    if day > today:
        return "upcoming"
    if day < joined:
        return "none"
    if recorded:
        return recorded
    if day == today:
        return "pending"
    return "present" if minutes else "absent"


def joined_day(user):
    return timezone.localtime(user.date_joined).date()


def compute_stats(user, today=None):
    today = today or timezone.localdate()
    by_day = {
        row["practiced_on"]: row["minutes"]
        for row in PracticeLog.objects.filter(user=user).values("practiced_on").annotate(minutes=Sum("minutes"))
    }
    current, longest = streaks(set(by_day), today)

    monday = today - timedelta(days=today.weekday())
    recorded = dict(DailyAttendance.objects.filter(user=user, day__gte=monday, day__lte=monday + timedelta(days=6)).values_list("day", "status"))
    joined = joined_day(user)
    week = []
    for i in range(7):
        d = monday + timedelta(days=i)
        week.append({
            "date": d.isoformat(), "weekday": WEEKDAYS[i], "minutes": by_day.get(d, 0),
            "is_today": d == today, "is_future": d > today,
            "status": day_status(d, today, joined, recorded.get(d), by_day.get(d, 0)),
        })

    return {
        "total_minutes": sum(by_day.values()),
        "today_minutes": by_day.get(today, 0),
        "week_minutes": sum(day["minutes"] for day in week),
        "classes_joined": PracticeLog.objects.filter(user=user, kind=PracticeLog.Kind.LIVE).count(),
        "streak": {"current": current, "longest": longest, "practiced_today": today in by_day},
        "week": week,
    }


def award_badges(user, now=None, practiced_on=None):
    """Give any badge the member has now earned. Returns the badges that are new."""
    now = now or timezone.now()
    local = timezone.localtime(now)
    stats = compute_stats(user, today=local.date())
    earned_now = {
        "first_breath": stats["total_minutes"] > 0,
        "streak_3": stats["streak"]["longest"] >= 3,
        "streak_7": stats["streak"]["longest"] >= 7,
        # before 7 AM, for a practice done today (so a back-dated entry cannot earn it)
        "early_bird": local.hour < 7 and (practiced_on is None or practiced_on == local.date()),
        "classes_10": stats["classes_joined"] >= 10,
        "zen_master": stats["total_minutes"] >= 1000,
    }
    have = set(UserBadge.objects.filter(user=user).values_list("badge__code", flat=True))
    wanted = [code for code, ok in earned_now.items() if ok and code not in have]
    new = list(Badge.objects.filter(code__in=wanted))
    UserBadge.objects.bulk_create([UserBadge(user=user, badge=b) for b in new], ignore_conflicts=True)
    return new
