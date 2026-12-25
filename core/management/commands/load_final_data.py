"""Load the real data of the final version (core/final_data.py). Safe to run more than once.

Usage: python manage.py load_final_data      (run it after load_skill_list)
- Creates the MEB curriculum map (19 skills: yes / partly / no). Rows that a teacher has already reviewed
  (reviewed_with_teacher = True) are not changed.
- Creates one listing for each firm that gave permission. A firm that already exists is left as it is, so a
  change made in the admin panel (for example publish_consent switched off) is kept.
- Switches the sample listings off, so real and sample data are not mixed on the site.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.final_data import CURRICULUM_NAME, FIRM_LISTINGS, NO, PARTLY, SKILL_MAP
from core.models import DataSource, Firm, Listing, School, SchoolSkill, Skill

REAL = DataSource.REAL
TITLE = "Beceri listesi (Week 7)"


class Command(BaseCommand):
    help = "Load the MEB skill map and the listings of the firms that gave permission."

    @transaction.atomic
    def handle(self, *args, **options):
        skills = {s.name_en: s for s in Skill.objects.filter(name_en__in=SKILL_MAP)}
        missing = [name for name in SKILL_MAP if name not in skills]
        if missing:
            raise CommandError(f"Run load_skill_list first. Missing skills: {', '.join(missing)}")

        school, _ = School.objects.get_or_create(name=CURRICULUM_NAME, data_source=REAL)
        for name, status in SKILL_MAP.items():
            row, _ = SchoolSkill.objects.get_or_create(
                school=school, skill=skills[name], defaults={"data_source": REAL})
            if not row.reviewed_with_teacher:
                row.taught, row.taught_partly, row.data_source = status != NO, status == PARTLY, REAL
                row.save()

        created = 0
        for label, sector, field_of_study, names in FIRM_LISTINGS:
            if Listing.objects.filter(title=TITLE, field_of_study=field_of_study, data_source=REAL,
                                      firm__sector=sector).exists():
                continue    # already loaded, even if the firm was renamed in the admin panel
            firm = Firm.objects.create(name=label, sector=sector, publish_consent=True, data_source=REAL)
            listing = Listing.objects.create(
                firm=firm, title=TITLE, type=Listing.Type.INTERNSHIP, field_of_study=field_of_study,
                experience_level="", data_source=REAL)     # "" = not given by the firm, not shown
            listing.skills.set(skills[name] for name in names)
            created += 1

        hidden = Listing.objects.filter(data_source=DataSource.SAMPLE, is_active=True).update(is_active=False)
        self.stdout.write(self.style.SUCCESS(
            f"Final data loaded: {len(SKILL_MAP)} skills in the map, {created} firm listing(s) created, "
            f"{hidden} sample listing(s) hidden."
        ))
