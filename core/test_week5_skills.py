"""Week 5 tests: loading the shared 19-skill list (core/skill_list.py)."""
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import DataSource, Listing, ListingSkill, SchoolSkill, Skill
from .skill_list import OLD_NAMES, SKILL_LIST


def run(cmd):
    call_command(cmd, stdout=StringIO())


class SkillListTests(TestCase):
    def test_list_has_19_unique_skills_with_valid_groups(self):
        self.assertEqual(len(SKILL_LIST), 19)
        self.assertEqual(len({en for _, en, _, _ in SKILL_LIST}), 19)
        self.assertEqual(len({tr for tr, _, _, _ in SKILL_LIST}), 19)
        valid = set(Skill.Category.values)
        self.assertTrue(all(cat in valid for _, _, cat, _ in SKILL_LIST))
        self.assertTrue(set(OLD_NAMES.values()) <= {en for _, en, _, _ in SKILL_LIST})

    def test_empty_database_gets_19_real_skills(self):
        run("load_skill_list")
        self.assertEqual(Skill.objects.count(), 19)
        self.assertFalse(Skill.objects.exclude(data_source=DataSource.REAL).exists())
        tig = Skill.objects.get(name_en="TIG welding")
        self.assertEqual((tig.name_tr, tig.category), ("TIG kaynağı", "welding"))
        self.assertTrue(tig.description.startswith("Source: "))

    def test_running_twice_adds_nothing(self):
        run("load_skill_list")
        run("load_skill_list")
        self.assertEqual(Skill.objects.count(), 19)

    def test_old_sample_skills_are_renamed_and_keep_their_links(self):
        run("load_sample_data")
        old = Skill.objects.get(name_en="CNC machine setup")
        listing_links = ListingSkill.objects.filter(skill=old).count()
        school_links = SchoolSkill.objects.filter(skill=old).count()
        self.assertGreater(listing_links, 0)

        run("load_skill_list")
        self.assertEqual(Skill.objects.count(), 19)              # 7 renamed + 12 new, no copies
        old.refresh_from_db()
        self.assertEqual(old.name_en, "CNC machine setup (work and tool zero)")
        self.assertEqual(old.name_tr, "CNC tezgâh ayarı (iş parçası ve takım sıfırlama)")
        self.assertEqual(ListingSkill.objects.filter(skill=old).count(), listing_links)
        self.assertEqual(SchoolSkill.objects.filter(skill=old).count(), school_links)
        # Sample listings stay sample.
        self.assertFalse(Listing.objects.exclude(data_source=DataSource.SAMPLE).exists())

    def test_sample_data_after_the_list_makes_no_copies(self):
        run("load_skill_list")
        run("load_sample_data")
        run("load_sample_data")
        self.assertEqual(Skill.objects.count(), 19)
        self.assertEqual(Listing.objects.count(), 3)

    def test_profile_and_firm_form_show_the_new_skills(self):
        run("load_sample_data")
        run("load_skill_list")
        for url in (reverse("profil"), reverse("firma")):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(len(response.context["beceriler"]), 19)
                self.assertContains(response, "CNC freze kullanımı")
                self.assertContains(response, "Hidrolik ve pnömatik devre şeması okuma")
