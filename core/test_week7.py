"""Week 7 tests: the "partly" value, the real skill map and firm listings, and the "Sample data" label."""
from collections import Counter
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.urls import reverse

from .final_data import FIRM_LISTINGS, SKILL_MAP
from .matching import teacher_dashboard
from .models import DataSource, Firm, Listing, SchoolSkill, Skill
from .skill_list import SKILL_LIST

LABEL = "Sample data"


def run(*names):
    for name in names:
        call_command(name, stdout=StringIO())


class FinalDataTests(TestCase):
    def load(self):
        run("load_sample_data", "load_skill_list", "load_final_data")

    def test_map_covers_the_approved_list_with_the_week5_counts(self):
        self.assertEqual(list(SKILL_MAP), [name_en for _, name_en, _, _ in SKILL_LIST])
        self.assertEqual(Counter(SKILL_MAP.values()), {"yes": 11, "partly": 6, "no": 2})

    def test_needs_the_skill_list_first(self):
        with self.assertRaises(CommandError):
            run("load_final_data")

    def test_second_run_adds_nothing_even_after_a_rename(self):
        self.load()
        Firm.objects.filter(name="Firma A").update(name="Yeni ad")
        counts = (Firm.objects.count(), Listing.objects.count(), SchoolSkill.objects.count())
        run("load_final_data")
        self.assertEqual(counts, (Firm.objects.count(), Listing.objects.count(), SchoolSkill.objects.count()))

    def test_teacher_page_shows_partly_and_the_gap(self):
        self.load()
        panel = teacher_dashboard()
        self.assertEqual((panel.is_sample, panel.firm_count), (False, len(FIRM_LISTINGS)))
        rows = {r.skill.name_en: r for r in panel.rows}
        self.assertTrue(rows["TIG (argon) welding"].partly)
        self.assertIs(rows["Basic electrical knowledge and control circuits"].taught, False)
        self.assertEqual((panel.gap_count, panel.partly_count), (2, 4))
        self.assertContains(self.client.get(reverse("ogretmen")), "Okulda kısmen öğretiliyor", count=4)

    def test_teacher_review_is_not_overwritten(self):
        self.load()
        row = SchoolSkill.objects.get(skill__name_en="TIG (argon) welding", data_source=DataSource.REAL)
        row.taught, row.taught_partly, row.reviewed_with_teacher = False, False, True
        row.save()
        run("load_final_data")
        row.refresh_from_db()
        self.assertFalse(row.taught)

    def test_sample_label_disappears_only_when_no_sample_listing_is_shown(self):
        run("load_sample_data", "load_skill_list")
        pages = [reverse(n) for n in ("index", "profil", "eslesmeler", "ogretmen", "firma")]
        for page in pages:
            self.assertContains(self.client.get(page), LABEL)
        run("load_final_data")
        for page in pages:
            self.assertNotContains(self.client.get(page), LABEL)

    def test_unknown_experience_and_hours_are_not_shown(self):
        self.load()
        skill = Skill.objects.get(name_en="TIG (argon) welding")
        response = self.client.get(reverse("eslesmeler"), {"beceri": skill.id})
        self.assertContains(response, "Firma B")
        self.assertNotContains(response, "Deneyim gerekmez")
        self.assertNotContains(response, "Örnek Firma")
