"""The public front page. Visitors who are not signed in see the department's public site;
staff who are signed in go straight to their dashboard, exactly as before."""
import os
from datetime import date

from django.db.models import Count, Sum
from django.shortcuts import redirect, render

from . import personal_views


def _stats():
    if os.environ.get("PUBLIC_SHOW_STATS", "1") == "0":
        return None
    try:
        from .models import Activity
        from .reports import fiscal_year_of, fy_label

        fy = fiscal_year_of(date.today())
        qs = Activity.objects.filter(
            status="approved", date__gte=date(fy, 7, 1), date__lte=date(fy + 1, 6, 30)
        )
        agg = qs.aggregate(n=Count("id"), m=Sum("male"), f=Sum("female"))
        done = agg["n"] or 0
        reached = (agg["m"] or 0) + (agg["f"] or 0)
        subs = qs.exclude(sub_county__isnull=True).values("sub_county").distinct().count()
        rows = [
            (done, "activities carried out"),
            (reached, "people reached"),
            (subs, "sub-counties visited"),
        ]
        rows = [r for r in rows if r[0]]
        if not rows:
            return None
        return {"fy": fy_label(fy), "rows": rows}
    except Exception:
        return None


def home(request):
    if request.user.is_authenticated:
        return personal_views.my_dashboard(request)
    try:
        return render(request, "core/public_home.html", {
            "stats": _stats(),
            "year": date.today().year,
            "phone": os.environ.get("PUBLIC_CONTACT_PHONE", ""),
            "email": os.environ.get("PUBLIC_CONTACT_EMAIL", ""),
        })
    def home(request):
    if request.user.is_authenticated:
        return personal_views.my_dashboard(request)

    return render(request, "core/public_home.html", {
        "stats": _stats(),
        "year": date.today().year,
        "phone": os.environ.get("PUBLIC_CONTACT_PHONE", ""),
        "email": os.environ.get("PUBLIC_CONTACT_EMAIL", ""),
    })