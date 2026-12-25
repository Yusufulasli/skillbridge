"""Matching rule and teacher-dashboard queries (see docs/week1/database-plan.md, sections 4 and 5)."""
from dataclasses import dataclass, field

from django.db.models import Count, Q

from .models import DataSource, Firm, Listing, School, SchoolSkill, Skill


def match_score(profile_skill_ids, listing_skill_ids):
    """score = |required ∩ student| / |required|.

    Returns (score, matched_ids, missing_ids), or None if the listing has no required skills.
    """
    profile_skill_ids = set(profile_skill_ids)
    listing_skill_ids = set(listing_skill_ids)
    if not listing_skill_ids:
        return None
    matched = listing_skill_ids & profile_skill_ids
    missing = listing_skill_ids - profile_skill_ids
    return len(matched) / len(listing_skill_ids), matched, missing


@dataclass
class MatchResult:
    listing: Listing
    score: float
    matched: list
    missing: list

    @property
    def matched_count(self):
        return len(self.matched)

    @property
    def required_count(self):
        return len(self.matched) + len(self.missing)


def visible_listing_q():
    """The one visibility rule, as a filter: active, and either sample data or a firm with publish consent.

    Listings sent through the firm form belong to a new firm with publish_consent=False, so they stay hidden
    (from matching and from the teacher page) until an admin approves the firm.
    """
    return Q(is_active=True) & (Q(data_source=DataSource.SAMPLE) | Q(firm__publish_consent=True))


def visible_listings():
    """Listings that may be shown on the site. Sample listings are always allowed
    (templates must show the 'Sample data' label for them)."""
    return (
        Listing.objects.filter(visible_listing_q())
        .select_related("firm")
        .prefetch_related("skills")
    )


def match_skills(skill_ids):
    """Rank visible listings for a set of skill ids. Nothing is read from or written to a student profile.

    Order: highest score, then more matched skills, then newest listing.
    """
    student_ids = set(skill_ids)
    results = []
    for listing in visible_listings():
        skills = {s.id: s for s in listing.skills.all()}
        outcome = match_score(student_ids, skills.keys())
        if outcome is None:
            continue
        score, matched, missing = outcome
        results.append(
            MatchResult(
                listing=listing,
                score=score,
                matched=sorted((skills[i] for i in matched), key=lambda s: s.name_en),
                missing=sorted((skills[i] for i in missing), key=lambda s: s.name_en),
            )
        )
    results.sort(key=lambda r: (-r.score, -len(r.matched), -r.listing.id))
    return results


def match_profile(profile):
    """Same ranking for a saved StudentProfile (uses match_skills, so both paths always agree)."""
    return match_skills(profile.skills.values_list("id", flat=True))


def most_wanted_skills(data_source=DataSource.REAL):
    """Skills ranked by the number of DISTINCT firms (with consent) whose active listings require them.

    By default only REAL data is counted. The teacher page asks for SAMPLE data only when no real data exists yet.
    """
    return (
        Skill.objects.filter(
            listings__is_active=True,
            listings__data_source=data_source,
            listings__firm__data_source=data_source,
            listings__firm__publish_consent=True,
        )
        .annotate(firm_count=Count("listings__firm", distinct=True))
        .order_by("-firm_count", "name_en")
    )


def curriculum_gap(school):
    """Skills wanted by at least one real firm that the school does not teach (or has no row for)."""
    taught_ids = SchoolSkill.objects.filter(
        school=school, taught=True, data_source=DataSource.REAL
    ).values_list("skill_id", flat=True)
    return most_wanted_skills().exclude(id__in=taught_ids)


@dataclass
class DemandRow:
    """One line of the teacher page.

    listing_count: active, visible listings that require the skill (the page is sorted by this).
    firm_count: distinct firms among those listings (one firm with many listings counts once).
    taught: True / False from SchoolSkill, or None when the school has not been reviewed for this skill yet.
    """

    skill: Skill
    firm_count: int
    taught: object
    listing_count: int = 0
    partly: bool = False    # taught, but only in part (SchoolSkill.taught_partly)


@dataclass
class TeacherDashboard:
    rows: list
    firm_count: int
    school: object
    is_sample: bool
    field_of_study: str = ""          # "" = all fields
    schools: list = field(default_factory=list)  # schools that can be chosen (same data source)

    @property
    def gap_count(self):
        return sum(1 for row in self.rows if row.taught is False)

    @property
    def partly_count(self):
        return sum(1 for row in self.rows if row.partly)


def _dashboard_listings(data_source, field_of_study=""):
    """Visible listings of one data source (listing and firm), optionally of one field of study."""
    listings = Listing.objects.filter(
        visible_listing_q(), data_source=data_source, firm__data_source=data_source
    )
    if field_of_study:
        listings = listings.filter(field_of_study=field_of_study)
    return listings


def _dashboard_for(data_source, field_of_study="", school_id=None):
    listings = _dashboard_listings(data_source, field_of_study)
    skills = (
        Skill.objects.filter(listings__in=listings)
        .annotate(
            listing_count=Count("listings", distinct=True),
            firm_count=Count("listings__firm", distinct=True),
        )
        .order_by("-listing_count", "-firm_count", "name_en")
    )

    schools = list(School.objects.filter(data_source=data_source).order_by("id"))
    # The chosen school if it exists in this data source, otherwise the first one (invalid ids are ignored).
    school = next((s for s in schools if s.id == school_id), schools[0] if schools else None)
    status = {}
    if school:
        status = {
            skill_id: (taught, taught and partly)
            for skill_id, taught, partly in SchoolSkill.objects.filter(
                school=school, data_source=data_source
            ).values_list("skill_id", "taught", "taught_partly")
        }

    rows = []
    for s in skills:
        taught, partly = status.get(s.id, (None, False))
        rows.append(DemandRow(
            skill=s, firm_count=s.firm_count, taught=taught, listing_count=s.listing_count, partly=partly))
    firm_count = Firm.objects.filter(listings__in=listings).distinct().count()
    return TeacherDashboard(
        rows=rows,
        firm_count=firm_count,
        school=school,
        is_sample=data_source == DataSource.SAMPLE,
        field_of_study=field_of_study,
        schools=schools,
    )


def teacher_dashboard(field_of_study="", school_id=None):
    """Real data if any real listing is visible; otherwise labelled sample data so the page is never empty.

    The choice does not depend on the field filter: when real data exists, an empty filtered result stays empty
    instead of silently switching to sample data.
    """
    has_real = _dashboard_listings(DataSource.REAL).exists()
    source = DataSource.REAL if has_real else DataSource.SAMPLE
    return _dashboard_for(source, field_of_study, school_id)
