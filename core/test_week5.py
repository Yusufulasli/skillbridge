"""Week 5 tests: the firm form shows what is wrong and keeps what the firm typed; the teacher page
shows the "results are not final" note."""
from django.test import TestCase
from django.urls import reverse

from .models import DataSource, Firm, Listing, Skill

REAL = DataSource.REAL


class FirmFormErrorMessageTests(TestCase):
    def setUp(self):
        self.skills = [Skill.objects.create(name_tr=f"b{i}", name_en=f"s{i}", data_source=REAL) for i in range(3)]

    def post(self, **changes):
        data = {
            "firm_name": "Firma A", "field_of_study": "machining", "type": "internship",
            "working_hours": "", "experience_level": "none", "skills": [self.skills[0].id],
        }
        data.update(changes)
        return self.client.post(reverse("firma"), data)

    def test_get_shows_no_errors(self):
        response = self.client.get(reverse("firma"))
        self.assertNotContains(response, "hata-ozeti")
        self.assertNotContains(response, 'aria-invalid="true"')

    def test_each_mistake_shows_its_own_message(self):
        cases = {
            "firm_name": ({"firm_name": "   "}, "Firma adını yazın."),
            "firm name too long": ({"firm_name": "x" * 161}, "Firma adı en fazla 160 karakter olabilir (şu an 161 karakter)."),
            "field_of_study": ({"field_of_study": ""}, "Bir alan / bölüm seçin."),
            "unknown field": ({"field_of_study": "textile"}, "Listeden bir alan / bölüm seçin."),
            "type": ({"type": ""}, "İlan türünü seçin"),
            "experience": ({"experience_level": "ten_years"}, "Deneyim düzeyini listeden seçin."),
            "hours": ({"working_hours": "x" * 61}, "Çalışma saatleri en fazla 60 karakter olabilir (şu an 61 karakter)."),
            "no skills": ({"skills": []}, "En az bir gerekli beceri seçin."),
            "unknown skill": ({"skills": [999999]}, "Seçilen beceri listede yok."),
        }
        for name, (change, message) in cases.items():
            with self.subTest(case=name):
                response = self.post(**change)
                self.assertEqual(response.status_code, 400)
                self.assertContains(response, "İlan kaydedilmedi", status_code=400)
                # Once in the list at the top, once next to the field.
                self.assertContains(response, message, count=2, status_code=400)
                self.assertContains(response, "form-alani-hata", status_code=400)   # the field is marked red
        self.assertEqual((Listing.objects.count(), Firm.objects.count()), (0, 0))

    def test_all_mistakes_at_once_are_listed_together(self):
        response = self.post(firm_name="", field_of_study="", skills=[])
        for message in ("Firma adını yazın.", "Bir alan / bölüm seçin.", "En az bir gerekli beceri seçin."):
            self.assertContains(response, message, count=2, status_code=400)
        self.assertContains(response, '<a href="#firma-adi">', status_code=400)
        self.assertContains(response, '<a href="#alan">', status_code=400)
        self.assertContains(response, '<a href="#beceriler">', status_code=400)
        self.assertContains(response, "<title>Hata: Yeni ilan", status_code=400)

    def test_what_the_firm_typed_is_kept_after_an_error(self):
        response = self.post(
            firm_name="Eser <CNC>", field_of_study="welding", type="visit", working_hours="08:00-17:00",
            experience_level="six_months", skills=[],
        )
        self.assertContains(response, 'value="Eser &lt;CNC&gt;"', status_code=400)   # kept and escaped
        self.assertContains(response, '<option value="welding" selected>', status_code=400)
        self.assertContains(response, 'value="visit" checked', status_code=400)
        self.assertContains(response, 'value="six_months" checked', status_code=400)
        self.assertContains(response, 'value="08:00-17:00"', status_code=400)

        response = self.post(firm_name="", skills=[self.skills[1].id, self.skills[2].id])
        html = response.content.decode()
        self.assertIn(f'value="{self.skills[1].id}" checked', html)
        self.assertIn(f'value="{self.skills[2].id}" checked', html)
        self.assertNotIn(f'value="{self.skills[0].id}" checked', html)

    def test_first_visit_keeps_the_old_defaults(self):
        html = self.client.get(reverse("firma")).content.decode()
        self.assertIn('value="internship" checked', html)
        self.assertIn('value="none" checked', html)
        self.assertNotIn(" selected", html)      # "Bölüm seçin" stays the first, empty choice
        self.assertNotIn('" checked', html.split('name="skills"', 1)[-1].split("</fieldset>")[0])


class TeacherNoteTests(TestCase):
    SAMPLE_NOTE = "Bu sonuçlar örnek veriye dayanıyor, MEB listesi gelene kadar kesin değil."
    REAL_NOTE = "Bu sonuçlar onaylanmış firma ilanlarına dayanıyor."

    def test_note_matches_the_data_the_page_shows(self):
        # No real listing yet: the page shows sample data and says so.
        response = self.client.get(reverse("ogretmen"))
        self.assertContains(response, self.SAMPLE_NOTE)
        self.assertNotContains(response, self.REAL_NOTE)

        # Week 6: once a real firm is approved, the page switches to real data, so the note must not
        # say "sample data" any more (found while testing the live site), but it still says "not final".
        firm = Firm.objects.create(name="F", data_source=REAL, publish_consent=True)
        listing = Listing.objects.create(firm=firm, title="L", data_source=REAL)
        listing.skills.add(Skill.objects.create(name_tr="b", name_en="s", data_source=REAL))
        response = self.client.get(reverse("ogretmen"))
        self.assertContains(response, self.REAL_NOTE)
        self.assertContains(response, "kesin değil")
        self.assertNotContains(response, self.SAMPLE_NOTE)
        # The "Sample data" label at the top must not be shown on a page with only real data.
        self.assertNotContains(response, "Sample data")

    def test_sample_label_is_shown_while_the_page_uses_sample_data(self):
        self.assertContains(self.client.get(reverse("ogretmen")), "Sample data")
        self.assertContains(self.client.get(reverse("index")), "Sample data")
