"""The public front page.

Visitors who are not signed in see the department's public site.
Staff who are signed in go straight to their dashboard, exactly as before.

Optional public settings (all read from environment variables, so they can be
changed in the Render dashboard without a code change):

    PUBLIC_SHOW_STATS       "0" hides the performance figures (default shown)
    PUBLIC_CONTACT_PHONE    e.g. "0700 000000"
    PUBLIC_CONTACT_EMAIL    e.g. "production@soroti.go.ug"
    PUBLIC_WHATSAPP         digits only, with country code, e.g. "256700000000"
    PUBLIC_ALERT            urgent notice shown in a banner; empty = no banner
    PUBLIC_LAST_UPDATED     e.g. "5 December 2026"
    PUBLIC_CONTACTS         JSON list of local officers, e.g.
        [{"subcounty": "Soroti City East", "name": "A. Name",
          "role": "Extension officer", "phone": "0700 000000"}]
"""

import json
import os
import re
from datetime import date

from django.db.models import Count, Sum
from django.shortcuts import render
from django.templatetags.static import static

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


def _whatsapp():
    """WhatsApp number as digits only (wa.me links need no + or spaces)."""
    return re.sub(r"\D", "", os.environ.get("PUBLIC_WHATSAPP", ""))


def _contacts():
    """Local officers from PUBLIC_CONTACTS (JSON). Bad or missing data = none."""
    raw = os.environ.get("PUBLIC_CONTACTS", "").strip()
    if not raw:
        return []

    try:
        data = json.loads(raw)
    except ValueError:
        return []

    if not isinstance(data, list):
        return []

    contacts = []
    for item in data:
        if not isinstance(item, dict) or not item.get("subcounty"):
            continue
        contacts.append(
            {
                "subcounty": str(item.get("subcounty", "")),
                "name": str(item.get("name", "")),
                "role": str(item.get("role", "")),
                "phone": str(item.get("phone", "")),
            }
        )
    return contacts


def _og_image(request):
    """Absolute URL for link previews (WhatsApp, Facebook). Optional."""
    try:
        return request.build_absolute_uri(static("core/letterhead_arms.png"))
    except Exception:
        return ""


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
            "whatsapp": _whatsapp(),
            "alert": os.environ.get("PUBLIC_ALERT", "").strip(),
            "updated": os.environ.get("PUBLIC_LAST_UPDATED", "").strip(),
            "contacts": _contacts(),
            "og_image": _og_image(request),
        },
    )
