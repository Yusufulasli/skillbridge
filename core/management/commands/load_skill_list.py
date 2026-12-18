"""Load the shared skill list (core/skill_list.py, 19 skills). Safe to run more than once.

Usage: python manage.py load_skill_list
- A skill that already exists (by its English name, or by an old name in OLD_NAMES) is updated in place,
  so listings, schools and student profiles that use it keep their links.
- If several existing skills became one skill in the list (for example the two old electrical skills), they
  are merged: the oldest record is kept, the links of the others move to it, and the others are deleted.
- A missing skill is created.
- Skills are marked data_source='real': the list comes from real firms and teachers. This changes nothing
  for listings or schools: they keep their own data_source.
- Skills that are not in the list and have no replacement are not deleted (an admin decides that by hand).
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import DataSource, ListingSkill, ProfileSkill, SchoolSkill, Skill
from core.skill_list import SKILL_LIST, names_for

# Link tables that point to a skill, with the other field of their unique pair.
LINKS = [(ListingSkill, "listing"), (SchoolSkill, "school"), (ProfileSkill, "profile")]


def merge_into(keep, extra):
    """Move every link of `extra` to `keep`, then delete `extra`.

    If `keep` already has a link to the same listing, school or profile, the link of `extra` is dropped
    (the unique pair allows only one).
    """
    for model, other in LINKS:
        for link in model.objects.filter(skill=extra):
            if model.objects.filter(skill=keep, **{other: getattr(link, other)}).exists():
                link.delete()
            else:
                link.skill = keep
                link.save(update_fields=["skill"])
    extra.delete()


class Command(BaseCommand):
    help = "Load the shared 19-skill list. Can be run many times."

    @transaction.atomic
    def handle(self, *args, **options):
        created = updated = merged = 0
        for name_tr, name_en, category, source in SKILL_LIST:
            values = {
                "name_tr": name_tr,
                "name_en": name_en,
                "category": category,
                "description": f"Source: {source}",
                "data_source": DataSource.REAL,
            }
            matches = list(Skill.objects.filter(name_en__in=names_for(name_en)).order_by("id"))
            if not matches:
                Skill.objects.create(**values)
                created += 1
                continue
            skill, extras = matches[0], matches[1:]
            for extra in extras:
                merge_into(skill, extra)
                merged += 1
            changed = [field for field, value in values.items() if getattr(skill, field) != value]
            if changed:
                for field in changed:
                    setattr(skill, field, values[field])
                skill.save(update_fields=changed)
            if changed or extras:
                updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Skill list loaded: {created} created, {updated} updated, {merged} merged, "
            f"{len(SKILL_LIST)} in the list, {Skill.objects.count()} skills in the database."
        ))
