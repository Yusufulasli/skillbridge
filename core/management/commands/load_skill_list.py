"""Load the shared skill list (core/skill_list.py, 19 skills). Safe to run more than once.

Usage: python manage.py load_skill_list
- A skill that already exists (by its English name, or by an old name in OLD_NAMES) is updated in place,
  so listings, schools and student profiles that use it keep their links.
- A missing skill is created.
- Skills are marked data_source='real': the list comes from real firms and teachers. This changes nothing
  for listings or schools: they keep their own data_source.
- Skills that are not in the list are not deleted (an admin decides that by hand).
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import DataSource, Skill
from core.skill_list import SKILL_LIST, names_for


class Command(BaseCommand):
    help = "Load the shared 19-skill list. Can be run many times."

    @transaction.atomic
    def handle(self, *args, **options):
        created = updated = 0
        for name_tr, name_en, category, source in SKILL_LIST:
            values = {
                "name_tr": name_tr,
                "name_en": name_en,
                "category": category,
                "description": f"Source: {source}",
                "data_source": DataSource.REAL,
            }
            skill = Skill.objects.filter(name_en__in=names_for(name_en)).order_by("id").first()
            if skill is None:
                Skill.objects.create(**values)
                created += 1
                continue
            changed = [field for field, value in values.items() if getattr(skill, field) != value]
            if changed:
                for field in changed:
                    setattr(skill, field, values[field])
                skill.save(update_fields=changed)
                updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Skill list loaded: {created} created, {updated} updated, "
            f"{len(SKILL_LIST)} in the list, {Skill.objects.count()} skills in the database."
        ))
