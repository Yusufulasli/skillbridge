import re

from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .forms import ListingForm
from .matching import match_skills, teacher_dashboard
from .models import FieldOfStudy, Skill, UsageLog
from .skill_list import in_list_order

# Valid values for the "alan" (field of study) parameter, taken from the model so they cannot drift apart.
# The same list is used by the student profile, the firm form and the teacher filter.
VALID_ALAN = {value for value, _label in FieldOfStudy.choices}

# Only plain ASCII digits, at most 9 of them (keeps ids inside the database integer range).
_ID_PATTERN = re.compile(r"[0-9]{1,9}")


def _template(name):
    """Try core/templates/core/<name> first, then core/templates/<name>, so both layouts work."""
    return [f"core/{name}", name]


def _clean_skill_ids(raw_values):
    """Keep only well-formed ids that exist in the Skill table. Everything else is dropped silently."""
    wanted = {int(v) for v in (r.strip() for r in raw_values) if _ID_PATTERN.fullmatch(v)}
    return set(Skill.objects.filter(id__in=wanted).values_list("id", flat=True))


@require_safe
def index(request):
    return render(request, _template("index.html"))


@require_safe
def profil(request):
    return render(request, _template("profil.html"), {"beceriler": in_list_order(Skill.objects.all())})


@require_safe
def eslesmeler(request):
    alan = request.GET.get("alan", "")
    if alan not in VALID_ALAN:
        alan = ""
    skill_ids = _clean_skill_ids(request.GET.getlist("beceri"))

    # No StudentProfile is created: matching works directly on the chosen skill ids.
    sonuclar = match_skills(skill_ids)

    # Anonymous usage log: only the event name and the time (no user, IP, browser or chosen skills).
    UsageLog.objects.create(event=UsageLog.Event.RUN_MATCH)

    context = {
        "sonuclar": sonuclar,
        "alan": alan,
        "secilen_beceriler": Skill.objects.filter(id__in=skill_ids),
    }
    return render(request, _template("eslesmeler.html"), context)


def _clean_alan(value):
    """A valid field of study, or "" (= all fields). Invalid values are dropped silently."""
    return value if value in VALID_ALAN else ""


def _clean_id(value):
    """A well-formed positive id as int, or None."""
    value = (value or "").strip()
    return int(value) if _ID_PATTERN.fullmatch(value) else None


@require_safe
def ogretmen(request):
    alan = _clean_alan(request.GET.get("alan", ""))
    panel = teacher_dashboard(field_of_study=alan, school_id=_clean_id(request.GET.get("okul")))

    # Anonymous usage log: only the event name and the time.
    UsageLog.objects.create(event=UsageLog.Event.VIEW_DASHBOARD)
    context = {
        "panel": panel,
        "alan": alan,
        "alanlar": FieldOfStudy.choices,  # for a future filter form: (value, Turkish label) pairs
    }
    return render(request, _template("ogretmen.html"), context)


# GET shows the form, POST saves it. CSRF is checked by CsrfViewMiddleware (the template has {% csrf_token %}).
@require_http_methods(["GET", "HEAD", "POST"])
def firma(request):
    if request.method == "POST":
        form = ListingForm(request.POST)
        if form.is_valid():
            form.save()
            # POST/redirect/GET: refreshing the thank-you page does not send the form again.
            return redirect("firma_tesekkur")
        status = 400
    else:
        form = ListingForm()
        status = 200
        UsageLog.objects.create(event=UsageLog.Event.VIEW_FIRM_FORM)

    context = {
        "form": form,
        "beceriler": in_list_order(Skill.objects.all()),
        # After a failed POST the ticked skills stay ticked (ids as strings, the same as in the HTML).
        "secili_beceriler": set(request.POST.getlist("skills")) if form.is_bound else set(),
    }
    return render(request, _template("firma.html"), context, status=status)


@require_safe
def firma_tesekkur(request):
    return render(request, _template("tesekkurler.html"))
