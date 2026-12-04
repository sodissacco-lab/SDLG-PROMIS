"""Downloads of the district quarterly report in the MAAIF format (Word, PDF, Excel)."""
from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse

from .exports import make_docx, make_pdf
from .maaif_report import build, excel
from .reports import fiscal_year_of, quarter_of

DISTRICT_ROLES = ("admin", "dpo", "head", "viewer")


def _int(v, default):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _built(request):
    u = request.user
    if not (u.is_superuser or u.role in DISTRICT_ROLES):
        raise Http404()
    today = date.today()
    fy = _int(request.GET.get("fy"), fiscal_year_of(today))
    q = _int(request.GET.get("quarter"), quarter_of(today))
    if q not in (1, 2, 3, 4):
        q = quarter_of(today)
    return build(fy, q)


def _send(content, ctype, name):
    r = HttpResponse(content, content_type=ctype)
    r["Content-Disposition"] = 'attachment; filename="%s"' % name
    return r


@login_required
def maaif_docx(request):
    data, tables = _built(request)
    return _send(make_docx(data, tables),
                 "application/vnd.openxmlformats-officedocument.wordprocessingml.document", data["filename"] + ".docx")


@login_required
def maaif_pdf(request):
    data, tables = _built(request)
    return _send(make_pdf(data, tables), "application/pdf", data["filename"] + ".pdf")


@login_required
def maaif_xlsx(request):
    data, tables = _built(request)
    return _send(excel(data, tables),
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", data["filename"] + ".xlsx")
