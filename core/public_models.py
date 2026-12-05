"""Content shown on the public homepage, editable in the Django admin.

PublicOfficer: local officers listed under "Report a problem".
PublicNotice:  short public notices; one marked as an alert shows as a banner.

Only what staff deliberately enter here is published. Staff phone numbers on
the User model are NOT shown publicly.
"""

from django.db import models
from django.utils import timezone


class PublicOfficer(models.Model):
    sub_county = models.ForeignKey(
        "core.SubCounty",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="Leave empty for a district-wide contact.",
    )
    name = models.CharField(max_length=100)
    role = models.CharField(
        max_length=100,
        blank=True,
        help_text="For example: Extension officer, Veterinary officer.",
    )
    phone = models.CharField(max_length=20, blank=True)
    show_on_site = models.BooleanField(
        "Show on the public website",
        default=True,
        help_text="Untick to hide this contact without deleting it.",
    )
    order = models.PositiveIntegerField(
        default=0, help_text="Lower numbers appear first."
    )

    class Meta:
        ordering = ["order", "sub_county__name", "name"]
        verbose_name = "Public contact"
        verbose_name_plural = "Public contacts"

    def __str__(self):
        place = self.sub_county.name if self.sub_county else "District"
        return f"{place}: {self.name}"


class PublicNotice(models.Model):
    title = models.CharField(max_length=140)
    body = models.TextField(
        blank=True,
        help_text="Keep it short and clear. Say what to do and who to call.",
    )
    posted = models.DateField(default=timezone.localdate)
    expires = models.DateField(
        null=True,
        blank=True,
        help_text="Optional. The notice disappears after this date.",
    )
    is_alert = models.BooleanField(
        "Show as an urgent banner",
        default=False,
        help_text="Use only for urgent matters such as a disease outbreak.",
    )
    published = models.BooleanField(
        default=True,
        help_text="Untick to hide this notice without deleting it.",
    )

    class Meta:
        ordering = ["-posted", "-id"]
        verbose_name = "Public notice"
        verbose_name_plural = "Public notices"

    def __str__(self):
        return self.title
