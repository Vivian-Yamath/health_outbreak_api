from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    Disease,
    District,
    Notification,
    Outbreak,
    Region,
    Report,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["email"]
    list_display = ["email", "full_name", "role", "region", "is_active"]
    list_filter = ["role", "region", "is_active"]
    search_fields = ["email", "full_name"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "role", "region")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "full_name", "role", "region", "password1", "password2"),
        }),
    )


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ["name", "status", "map_x", "map_y"]


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ["name", "region"]
    list_filter = ["region"]


@admin.register(Disease)
class DiseaseAdmin(admin.ModelAdmin):
    list_display = ["name"]


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["disease", "cases", "region", "district", "date", "status", "submitted_by"]
    list_filter = ["status", "region", "disease"]
    search_fields = ["symptoms"]


@admin.register(Outbreak)
class OutbreakAdmin(admin.ModelAdmin):
    list_display = ["disease", "region", "level", "weekly_trend", "is_active"]
    list_filter = ["level", "region", "is_active"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "severity", "region", "is_read", "created_at"]
    list_filter = ["severity", "is_read"]
