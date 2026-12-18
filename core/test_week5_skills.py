"""Week 5-6 tests: loading the shared 19-skill list (core/skill_list.py), the final list approved in Week 5."""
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
        tig = Skill.objects.get(name_en="TIG (argon) welding")
        self.assertEqual((tig.name_tr, tig.category), ("TIG (argon) kaynağı", "welding"))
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
        self.assertEqual(old.name_en, "CNC lathe operation and setup")
        self.assertEqual(old.name_tr, "CNC torna kullanımı ve ayarı")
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
                self.assertContains(response, "CNC freze / işleme merkezi kullanımı")
                self.assertContains(response, "Hidrolik ve pnömatik sistemler")
                self.assertContains(response, "Gazaltı (MIG/MAG) kaynağı")
                self.assertContains(response, "Temel PLC ve endüstriyel otomasyon bilgisi")
                self.assertNotContains(response, "Kalite kontrol")

    def test_final_list_has_the_new_skills_and_no_quality_check(self):
        names = {en for _, en, _, _ in SKILL_LIST}
        for new in ("Operating conventional (universal) milling machines",
                    "Shielded metal arc welding (SMAW / stick welding)",
                    "Gas metal arc welding (MIG / MAG)",
                    "Sheet metal forming and press operation",
                    "Basic PLC and industrial automation knowledge"):
            self.assertIn(new, names)
        self.assertNotIn("Quality check: comparing measurements to drawing tolerances", names)

    def test_two_old_skills_that_became_one_are_merged_with_their_links(self):
        # The Week 4 proposal had two electrical skills; the final list has one.
        run("load_sample_data")
        meters = Skill.objects.create(name_tr="Elektrik ölçü aletleri", name_en="Using electrical meters (multimeter, clamp meter)")
        drawings = Skill.objects.create(name_tr="Alçak gerilim projesi", name_en="Reading low voltage electrical drawings")
        listing = Listing.objects.first()
        ListingSkill.objects.create(listing=listing, skill=meters)
        ListingSkill.objects.create(listing=listing, skill=drawings)    # same listing: must not become a copy
        school = SchoolSkill.objects.first().school
        SchoolSkill.objects.create(school=school, skill=drawings, taught=False)

        run("load_skill_list")
        self.assertEqual(Skill.objects.count(), 19)
        electrical = Skill.objects.get(name_en="Basic electrical knowledge and control circuits")
        self.assertEqual(electrical.id, meters.id)                     # the oldest record is kept
        self.assertFalse(Skill.objects.filter(id=drawings.id).exists())
        self.assertEqual(ListingSkill.objects.filter(listing=listing, skill=electrical).count(), 1)
        self.assertEqual(SchoolSkill.objects.filter(school=school, skill=electrical).count(), 1)

        run("load_skill_list")                                         # a second run changes nothing
        self.assertEqual(Skill.objects.count(), 19)

    def test_profile_and_firm_form_list_skills_in_the_approved_order(self):
        run("load_sample_data")
        run("load_skill_list")
        expected = [tr for tr, _, _, _ in SKILL_LIST]
        for url in (reverse("profil"), reverse("firma")):
            with self.subTest(url=url):
                shown = [skill.name_tr for skill in self.client.get(url).context["beceriler"]]
                self.assertEqual(shown, expected)


class HomePageLinkTests(TestCase):
    def test_all_three_buttons_open_their_pages(self):
        response = self.client.get(reverse("index"))
        for name in ("profil", "ogretmen", "firma"):
            with self.subTest(name=name):
                self.assertContains(response, f'href="{reverse(name)}"')
        self.assertNotContains(response, 'href="#"')
