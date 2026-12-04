
"""The public front page.

Visitors who are not signed in see the department's public site.
Staff who are signed in go straight to their dashboard, exactly as before.
"""

import os
from datetime import date

from django.db.models import Count, Sum
from django.shortcuts import render

from . import personal_views


def _stats():
    """Return public statistics for the current financial year."""
    if os.environ.get("PUBLIC_SHOW_STATS", "1") == "0":
        return None

    try:
        from .models import Activity
        from .reports import fiscal_year_of, fy_label

        fy = fiscal_year_of(date.today())

        qs = Activity.objects.filter(
            status="approved",
            date__gte=date(fy, 7, 1),
            date__lte=date(fy + 1, 6, 30),
        )

        agg = qs.aggregate(
            n=Count("id"),
            m=Sum("male"),
            f=Sum("female"),
        )

        done = agg["n"] or 0
        reached = (agg["m"] or 0) + (agg["f"] or 0)

        subs = (
            qs.exclude(sub_county__isnull=True)
            .values("sub_county")
            .distinct()
            .count()
        )

        rows = [
            (done, "activities carried out"),
            (reached, "people reached"),
            (subs, "sub-counties visited"),
        ]

        rows = [row for row in rows if row[0]]

        if not rows:
            return None

        return {
            "fy": fy_label(fy),
            "rows": rows,
        }

    except Exception:
        # Public statistics are optional.
        # A statistics error should not prevent the homepage from loading.
        return None


def home(request):
    """Display the public homepage or the staff dashboard."""

    # Preserve the existing dashboard behavior for signed-in staff.
    if request.user.is_authenticated:
        return personal_views.my_dashboard(request)

    # Display the public homepage to visitors who are not signed in.
    return render(
        request,
        "core/public_home.html",
        {
            "stats": _stats(),
            "year": date.today().year,
            "phone": os.environ.get("PUBLIC_CONTACT_PHONE", ""),
            "email": os.environ.get("PUBLIC_CONTACT_EMAIL", ""),
        },
    )
