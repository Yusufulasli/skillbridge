from django.contrib import admin

from .models import (
    Firm, Listing, ListingSkill, ProfileSkill, School, SchoolSkill, Skill, StudentProfile, UsageLog,
)

admin.site.site_header = "SkillBridge Kayseri admin"


class ListingSkillInline(admin.TabularInline):
    model = ListingSkill
    extra = 1


class ProfileSkillInline(admin.TabularInline):
    model = ProfileSkill
    extra = 0


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name_en", "name_tr", "category", "data_source")
    list_filter = ("category", "data_source")
    search_fields = ("name_en", "name_tr")


@admin.register(Firm)
class FirmAdmin(admin.ModelAdmin):
    list_display = ("name", "sector", "size", "publish_consent", "data_source")
    list_filter = ("sector", "size", "publish_consent", "data_source")
    search_fields = ("name",)


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "title", "firm", "type", "field_of_study", "working_hours", "experience_level",
        "is_active", "firm_approved", "data_source",
    )
    list_filter = (
        "field_of_study", "type", "experience_level", "is_active", "firm__publish_consent", "data_source",
    )
    search_fields = ("title", "firm__name", "working_hours")
    list_select_related = ("firm",)
    inlines = [ListingSkillInline]
    actions = ["approve_firms"]

    @admin.display(boolean=True, description="Firm approved", ordering="firm__publish_consent")
    def firm_approved(self, obj):
        # Real listings are shown on the site only when this is ticked (see matching.visible_listing_q).
        return obj.firm.publish_consent

    @admin.action(description="Approve the firms of the selected listings (publish_consent = True)")
    def approve_firms(self, request, queryset):
        firm_ids = queryset.values_list("firm_id", flat=True)
        updated = Firm.objects.filter(id__in=firm_ids, publish_consent=False).update(publish_consent=True)
        self.message_user(request, f"{updated} firm(s) approved.")


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("name", "data_source")
    list_filter = ("data_source",)


@admin.register(SchoolSkill)
class SchoolSkillAdmin(admin.ModelAdmin):
    list_display = ("school", "skill", "taught", "taught_partly", "workshop_ready", "reviewed_with_teacher", "data_source")
    list_filter = ("taught", "taught_partly", "workshop_ready", "reviewed_with_teacher", "data_source", "school")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "field_of_study", "created_at")
    inlines = [ProfileSkillInline]


@admin.register(UsageLog)
class UsageLogAdmin(admin.ModelAdmin):
    list_display = ("event", "timestamp")
    list_filter = ("event",)
