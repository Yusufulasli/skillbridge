"""SkillBridge Kayseri data model (see docs/week1/database-plan.md).

Design rules:
- One shared Skill list used by firms, schools and students.
- Every content table has data_source = real / sample.
- No personal student data and no IP addresses are stored.
"""
import uuid

from django.db import models


class DataSource(models.TextChoices):
    REAL = "real", "Real"
    SAMPLE = "sample", "Sample"


class FieldOfStudy(models.TextChoices):
    """Field of study (bölüm). Shared by StudentProfile and Listing so both always offer the same options.

    Values are stored in the database; the Turkish labels are what admin and get_..._display() show.
    """

    MACHINING = "machining", "Talaşlı imalat"
    WELDING = "welding", "Kaynak"
    AUTOMATION = "automation", "Endüstriyel otomasyon"
    ELECTRICAL = "electrical", "Elektrik"
    OTHER = "other", "Diğer"


class SourceModel(models.Model):
    """Abstract base: marks every record as real or sample data."""

    data_source = models.CharField(
        max_length=10, choices=DataSource.choices, default=DataSource.SAMPLE
    )

    class Meta:
        abstract = True

    @property
    def is_sample(self):
        return self.data_source == DataSource.SAMPLE


class Skill(SourceModel):
    class Category(models.TextChoices):
        MACHINING = "machining", "Machining"
        WELDING = "welding", "Welding"
        AUTOMATION = "automation", "Automation"
        TECHNICAL_DRAWING = "technical_drawing", "Technical drawing"
        MAINTENANCE = "maintenance", "Maintenance"
        ASSEMBLY = "assembly", "Assembly"
        # Week 5: new groups from the 19-skill list (core/skill_list.py).
        ELECTRICAL = "electrical", "Electrical"
        MEASUREMENT_QUALITY = "measurement_quality", "Measurement & quality"
        OTHER = "other", "Other"

    name_tr = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.OTHER)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["category", "name_en"]

    def __str__(self):
        return self.name_en


class Firm(SourceModel):
    class Sector(models.TextChoices):
        METAL_PRODUCTS = "metal_products", "Metal products"
        MACHINERY = "machinery", "Machinery"
        AUTOMOTIVE_PARTS = "automotive_parts", "Automotive parts"
        CASTING = "casting", "Casting"
        OTHER = "other", "Other"

    class Size(models.TextChoices):
        SMALL = "small", "Small"
        MEDIUM = "medium", "Medium"

    name = models.CharField(max_length=160, help_text="Use a label like 'Firm A' if the firm does not want its name shown.")
    sector = models.CharField(max_length=30, choices=Sector.choices, default=Sector.OTHER)
    size = models.CharField(max_length=10, choices=Size.choices, default=Size.SMALL)
    publish_consent = models.BooleanField(
        default=False, help_text="The firm agreed that its skill list may be shown. Required for real firms."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Listing(SourceModel):
    class Type(models.TextChoices):
        INTERNSHIP = "internship", "Staj"
        ENTRY_LEVEL_JOB = "entry_level_job", "İş"
        VISIT = "visit", "Firma ziyareti"

    class ExperienceLevel(models.TextChoices):
        NONE = "none", "Deneyim gerekmez"
        INTERNSHIP_OR_WORKSHOP = "internship_or_workshop", "Staj veya okul atölyesi deneyimi yeterli"
        SIX_MONTHS = "six_months", "En az 6 ay iş deneyimi"

    firm = models.ForeignKey(Firm, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=160)
    type = models.CharField(max_length=20, choices=Type.choices, default=Type.INTERNSHIP)
    # Week 4 firm feedback: Firm D wants the field chosen first, Firm A wants hours and experience level.
    # Defaults keep listings created before these fields existed valid.
    field_of_study = models.CharField(max_length=20, choices=FieldOfStudy.choices, default=FieldOfStudy.OTHER)
    working_hours = models.CharField(max_length=60, blank=True, help_text="e.g. 'Hafta içi 08:00–17:00'")
    experience_level = models.CharField(
        max_length=30, choices=ExperienceLevel.choices, default=ExperienceLevel.NONE
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    skills = models.ManyToManyField(Skill, through="ListingSkill", related_name="listings")

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.title} ({self.firm})"


class ListingSkill(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["listing", "skill"], name="unique_listing_skill")]

    def __str__(self):
        return f"{self.listing_id}:{self.skill_id}"


class School(SourceModel):
    name = models.CharField(max_length=200)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class SchoolSkill(SourceModel):
    """Skill map: is a skill taught at this school or not?"""

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="school_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="school_skills")
    taught = models.BooleanField(default=False)
    # Week 7: "partly" is stored next to taught, so existing yes/no rows stay valid. It only counts when taught=True.
    taught_partly = models.BooleanField(
        default=False, help_text="Tick together with 'taught' if it is taught only in part (little practice, elective)."
    )
    where_taught = models.CharField(max_length=160, blank=True, help_text="Course or workshop name")
    workshop_ready = models.BooleanField(default=False, help_text="Does the workshop have the needed machine?")
    reviewed_with_teacher = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["school", "skill"], name="unique_school_skill")]

    def __str__(self):
        return f"{self.school} - {self.skill} ({self.status_label})"

    @property
    def status_label(self):
        if not self.taught:
            return "not taught"
        return "partly taught" if self.taught_partly else "taught"


class StudentProfile(models.Model):
    """Anonymous profile: random code + field of study + skills. No personal data."""

    # Old name kept so existing code (e.g. views.VALID_ALAN) keeps working.
    Field = FieldOfStudy

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    field_of_study = models.CharField(max_length=20, choices=FieldOfStudy.choices, default=FieldOfStudy.OTHER)
    created_at = models.DateTimeField(auto_now_add=True)
    skills = models.ManyToManyField(Skill, through="ProfileSkill", related_name="profiles")

    def __str__(self):
        return str(self.id)


class ProfileSkill(models.Model):
    profile = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["profile", "skill"], name="unique_profile_skill")]


class UsageLog(models.Model):
    """Anonymized usage log: no user id, no IP address, no user agent."""

    class Event(models.TextChoices):
        VIEW_STUDENT_PAGE = "view_student_page", "View student page"
        VIEW_DASHBOARD = "view_dashboard", "View teacher dashboard"
        RUN_MATCH = "run_match", "Run match"
        VIEW_FIRM_FORM = "view_firm_form", "View firm form"

    event = models.CharField(max_length=30, choices=Event.choices)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]
