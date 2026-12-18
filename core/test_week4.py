"""Week 4 tests: new listing fields, firm form, approval rule, teacher page counts and filters, sample data."""
from io import StringIO

from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .matching import match_skills, teacher_dashboard
from .models import (
    DataSource, FieldOfStudy, Firm, Listing, ListingSkill, School, SchoolSkill, Skill, StudentProfile, UsageLog,
)

REAL, SAMPLE = DataSource.REAL, DataSource.SAMPLE


def make_skills(n, source=REAL):
    return [Skill.objects.create(name_tr=f"b{i}", name_en=f"skill{i}", data_source=source) for i in range(n)]


def make_listing(firm, skills, title="L", source=REAL, active=True, **extra):
    listing = Listing.objects.create(firm=firm, title=title, data_source=source, is_active=active, **extra)
    for s in skills:
        ListingSkill.objects.create(listing=listing, skill=s)
    return listing


class NewListingFieldTests(TestCase):
    def setUp(self):
        self.firm = Firm.objects.create(name="F", data_source=REAL, publish_consent=True)

    def test_defaults_for_listings_created_without_the_new_fields(self):
        listing = Listing.objects.create(firm=self.firm, title="old style")
        listing.refresh_from_db()
        self.assertEqual(listing.field_of_study, "other")
        self.assertEqual(listing.working_hours, "")
        self.assertEqual(listing.experience_level, "none")
        self.assertEqual(listing.get_experience_level_display(), "Deneyim gerekmez")

    def test_new_fields_are_saved(self):
        listing = Listing.objects.create(
            firm=self.firm, title="x", field_of_study=FieldOfStudy.ELECTRICAL,
            working_hours="Hafta içi 08:00–17:00", experience_level=Listing.ExperienceLevel.SIX_MONTHS,
        )
        listing.refresh_from_db()
        self.assertEqual(
            (listing.field_of_study, listing.working_hours, listing.experience_level),
            ("electrical", "Hafta içi 08:00–17:00", "six_months"),
        )
        self.assertEqual(listing.get_field_of_study_display(), "Elektrik")

    def test_student_profile_and_listing_share_the_same_field_options(self):
        listing_choices = Listing._meta.get_field("field_of_study").choices
        profile_choices = StudentProfile._meta.get_field("field_of_study").choices
        self.assertEqual(listing_choices, profile_choices)
        self.assertEqual(
            [v for v, _ in listing_choices], ["machining", "welding", "automation", "electrical", "other"]
        )
        self.assertIs(StudentProfile.Field, FieldOfStudy)  # old name still works


class FirmFormTests(TestCase):
    def setUp(self):
        self.skills = make_skills(3)

    def valid_data(self, **changes):
        data = {
            "firm_name": "Firma A",
            "field_of_study": "machining",
            "type": "internship",
            "working_hours": "Hafta içi 08:00–17:00",
            "experience_level": "internship_or_workshop",
            "skills": [self.skills[0].id, self.skills[2].id],
        }
        data.update(changes)
        return data

    def test_get_shows_form_with_all_skills_and_logs_the_visit(self):
        self.assertEqual(reverse("firma"), "/firma/")
        response = self.client.get(reverse("firma"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.context["beceriler"]), set(self.skills))
        self.assertContains(response, 'name="field_of_study"')
        self.assertEqual(list(UsageLog.objects.values_list("event", flat=True)), [UsageLog.Event.VIEW_FIRM_FORM])

    def test_valid_post_creates_unapproved_real_listing_and_redirects(self):
        response = self.client.post(reverse("firma"), self.valid_data())
        self.assertRedirects(response, reverse("firma_tesekkur"))
        listing = Listing.objects.get()
        self.assertEqual(listing.firm.name, "Firma A")
        self.assertFalse(listing.firm.publish_consent)
        self.assertEqual((listing.data_source, listing.firm.data_source), (REAL, REAL))
        self.assertTrue(listing.is_active)
        self.assertEqual(listing.field_of_study, "machining")
        self.assertEqual(listing.type, "internship")
        self.assertEqual(listing.working_hours, "Hafta içi 08:00–17:00")
        self.assertEqual(listing.experience_level, "internship_or_workshop")
        self.assertEqual(listing.title, "Staj - Talaşlı imalat")
        self.assertEqual(set(listing.skills.all()), {self.skills[0], self.skills[2]})

    def test_thank_you_page(self):
        response = self.client.get(reverse("firma_tesekkur"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "onayladıktan sonra")

    def test_working_hours_may_be_empty(self):
        self.client.post(reverse("firma"), self.valid_data(working_hours=""))
        self.assertEqual(Listing.objects.get().working_hours, "")

    def test_invalid_data_returns_400_and_saves_nothing(self):
        cases = {
            "no firm name": {"firm_name": ""},
            "firm name too long": {"firm_name": "x" * 161},
            "no field": {"field_of_study": ""},
            "unknown field": {"field_of_study": "textile"},
            "unknown type": {"type": "job"},
            "unknown experience": {"experience_level": "ten_years"},
            "hours too long": {"working_hours": "x" * 61},
            "no skills": {"skills": []},
            "skill does not exist": {"skills": [999999]},
            "skill not a number": {"skills": ["abc"]},
        }
        for name, change in cases.items():
            with self.subTest(case=name):
                response = self.client.post(reverse("firma"), self.valid_data(**change))
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.context["form"].is_valid())
        self.assertEqual((Listing.objects.count(), Firm.objects.count()), (0, 0))

    def test_post_without_csrf_token_is_rejected(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse("firma"), self.valid_data())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Listing.objects.count(), 0)

    def test_approved_firm_name_does_not_publish_without_review(self):
        approved = Firm.objects.create(name="Firma A", data_source=REAL, publish_consent=True)
        self.client.post(reverse("firma"), self.valid_data())
        listing = Listing.objects.get()
        self.assertNotEqual(listing.firm, approved)       # a new, unapproved firm was created
        self.assertFalse(listing.firm.publish_consent)

    def test_other_methods_are_not_allowed(self):
        self.assertEqual(self.client.put(reverse("firma")).status_code, 405)
        self.assertEqual(self.client.post(reverse("firma_tesekkur")).status_code, 405)


class ApprovalRuleTests(TestCase):
    """A listing sent through the form is hidden from matching and the teacher page until the admin approves."""

    def setUp(self):
        self.skills = make_skills(2)
        self.client.post(reverse("firma"), {
            "firm_name": "Firma A", "field_of_study": "welding", "type": "entry_level_job",
            "working_hours": "", "experience_level": "none", "skills": [self.skills[0].id],
        })
        self.listing = Listing.objects.get()

    def test_not_in_matching_or_teacher_page_before_approval(self):
        self.assertEqual(match_skills([self.skills[0].id]), [])
        response = self.client.get(reverse("eslesmeler"), {"beceri": [self.skills[0].id]})
        self.assertEqual(response.context["sonuclar"], [])
        self.assertEqual(teacher_dashboard().rows, [])

    def test_shown_after_the_firm_is_approved(self):
        Firm.objects.filter(id=self.listing.firm_id).update(publish_consent=True)
        self.assertEqual([r.listing for r in match_skills([self.skills[0].id])], [self.listing])
        self.assertEqual([r.skill for r in teacher_dashboard().rows], [self.skills[0]])


class MatchCardTests(TestCase):
    def test_hours_and_experience_reach_the_template_through_match_result(self):
        skills = make_skills(1)
        firm = Firm.objects.create(name="F", data_source=REAL, publish_consent=True)
        make_listing(firm, skills, working_hours="Hafta içi 08:00–17:00",
                     experience_level=Listing.ExperienceLevel.SIX_MONTHS)
        response = self.client.get(reverse("eslesmeler"), {"beceri": [skills[0].id]})
        result = response.context["sonuclar"][0]
        self.assertEqual(result.listing.working_hours, "Hafta içi 08:00–17:00")
        self.assertEqual(result.listing.experience_level, "six_months")
        self.assertContains(response, "Hafta içi 08:00–17:00")
        self.assertContains(response, "En az 6 ay iş deneyimi")

    def test_electrical_is_a_valid_alan_for_the_profile(self):
        response = self.client.get(reverse("eslesmeler"), {"alan": "electrical"})
        self.assertEqual(response.context["alan"], "electrical")


class TeacherCountTests(TestCase):
    def setUp(self):
        self.s = make_skills(4)
        self.f1 = Firm.objects.create(name="F1", data_source=REAL, publish_consent=True)
        self.f2 = Firm.objects.create(name="F2", data_source=REAL, publish_consent=True)
        # skill1: 3 listings from 1 firm; skill0: 2 listings from 2 firms; skill2: 1 listing; skill3: none
        make_listing(self.f1, [self.s[1], self.s[0]], "a", field_of_study="machining")
        make_listing(self.f1, [self.s[1]], "b", field_of_study="machining")
        make_listing(self.f1, [self.s[1], self.s[2]], "c", field_of_study="welding")
        make_listing(self.f2, [self.s[0]], "d", field_of_study="welding")
        # not counted: inactive, unapproved firm, sample data
        make_listing(self.f2, [self.s[3]], "inactive", active=False)
        hidden = Firm.objects.create(name="N", data_source=REAL, publish_consent=False)
        make_listing(hidden, [self.s[3], self.s[2]], "hidden")
        self.school = School.objects.create(name="Okul 1", data_source=REAL)
        SchoolSkill.objects.create(school=self.school, skill=self.s[1], taught=True, data_source=REAL)
        SchoolSkill.objects.create(school=self.school, skill=self.s[0], taught=False, data_source=REAL)

    def rows(self, **params):
        panel = self.client.get(reverse("ogretmen"), params).context["panel"]
        return [(r.skill.name_en, r.listing_count, r.firm_count, r.taught) for r in panel.rows]

    def test_counts_active_listings_and_sorts_most_wanted_first(self):
        self.assertEqual(self.rows(), [
            ("skill1", 3, 1, True),
            ("skill0", 2, 2, False),
            ("skill2", 1, 1, None),
        ])

    def test_field_filter(self):
        self.assertEqual(self.rows(alan="welding"), [
            ("skill0", 1, 1, False),
            ("skill1", 1, 1, True),
            ("skill2", 1, 1, None),
        ])
        response = self.client.get(reverse("ogretmen"), {"alan": "welding"})
        self.assertEqual(response.context["alan"], "welding")
        self.assertEqual(response.context["panel"].firm_count, 2)

    def test_field_filter_with_no_listings_stays_empty_and_real(self):
        panel = self.client.get(reverse("ogretmen"), {"alan": "electrical"}).context["panel"]
        self.assertEqual(panel.rows, [])
        self.assertFalse(panel.is_sample)

    def test_invalid_filter_values_are_ignored(self):
        for junk in ("zzz", "", "MACHINING", "machining'--", "1"):
            with self.subTest(alan=junk):
                response = self.client.get(reverse("ogretmen"), {"alan": junk, "okul": "abc"})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["alan"], "")
                self.assertEqual(len(response.context["panel"].rows), 3)

    def test_school_choice(self):
        other = School.objects.create(name="Okul 2", data_source=REAL)
        SchoolSkill.objects.create(school=other, skill=self.s[1], taught=False, data_source=REAL)
        panel = self.client.get(reverse("ogretmen"), {"okul": other.id}).context["panel"]
        self.assertEqual(panel.school, other)
        self.assertEqual({r.skill.name_en: r.taught for r in panel.rows}["skill1"], False)
        self.assertEqual(panel.schools, [self.school, other])
        # unknown id -> first school
        self.assertEqual(self.client.get(reverse("ogretmen"), {"okul": 999999}).context["panel"].school, self.school)


class SampleDataWeek4Tests(TestCase):
    def run_command(self):
        call_command("load_sample_data", stdout=StringIO())

    def test_sample_listings_get_the_new_fields_and_no_duplicates(self):
        self.run_command()
        self.run_command()
        self.assertEqual(Listing.objects.count(), 3)
        a = Listing.objects.get(firm__name="Örnek Firma A")
        self.assertEqual(
            (a.field_of_study, a.working_hours, a.experience_level),
            ("machining", "Hafta içi 08:00–17:00", "internship_or_workshop"),
        )
        self.assertFalse(Listing.objects.filter(working_hours="").exists())
        self.assertEqual(set(Firm.objects.values_list("name", flat=True)),
                         {"Örnek Firma A", "Örnek Firma B", "Örnek Firma C"})

    def test_old_sample_listings_are_filled_in(self):
        firm = Firm.objects.create(name="Örnek Firma B", data_source=SAMPLE, publish_consent=True)
        Listing.objects.create(firm=firm, title="Örnek iş ilanı B", data_source=SAMPLE)  # made before week 4
        self.run_command()
        b = Listing.objects.get(firm__name="Örnek Firma B")
        self.assertEqual((b.field_of_study, b.experience_level), ("welding", "six_months"))
        self.assertEqual(Listing.objects.filter(firm__name="Örnek Firma B").count(), 1)


class ListingAdminTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser("admin", password="x-test-only"))
        self.firm = Firm.objects.create(name="Firma A", data_source=REAL, publish_consent=False)
        self.listing = make_listing(self.firm, [], "ilan", field_of_study="electrical", working_hours="Cuma 13:00–16:00")

    def test_changelist_shows_new_fields_and_filters(self):
        url = reverse("admin:core_listing_changelist")
        response = self.client.get(url, {"field_of_study__exact": "electrical", "firm__publish_consent__exact": "0"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["cl"].result_list), [self.listing])
        for text in ("Cuma 13:00–16:00", "Elektrik", "field_of_study", "experience_level", "firm__publish_consent"):
            self.assertContains(response, text)

    def test_approve_action_sets_publish_consent(self):
        self.client.post(reverse("admin:core_listing_changelist"), {
            "action": "approve_firms", "_selected_action": [self.listing.id],
        })
        self.firm.refresh_from_db()
        self.assertTrue(self.firm.publish_consent)
