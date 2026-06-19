from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import (
    Disease,
    District,
    Notification,
    Outbreak,
    Region,
    Report,
    ReportStatus,
    Role,
    RiskLevel,
    Severity,
)

User = get_user_model()

REGIONS = [
    # name, map_x, map_y, status
    ("Dar es Salaam", 42, 46, Severity.CRITICAL),
    ("Arusha", 18, 20, Severity.NORMAL),
    ("Mwanza", 65, 28, Severity.WARNING),
    ("Dodoma", 52, 62, Severity.WARNING),
]

DISTRICTS = {
    "Dar es Salaam": ["Ilala", "Kinondoni"],
    "Mwanza": ["Nyamagana"],
    "Dodoma": ["Dodoma Urban"],
    "Arusha": ["Arusha Urban"],
}

DISEASES = ["Malaria", "Cholera", "Dengue", "COVID-19"]

# email, name, role, region, password
USERS = [
    ("admin@health.go.tz", "Dr. Asha Mwakalebela", Role.ADMIN, None, "password123"),
    ("cmo.dar@health.go.tz", "Dr. Omari Mkapa", Role.CMO, "Dar es Salaam", "password123"),
    ("officer.mwanza@health.go.tz", "Neema Shaaban", Role.HEALTH_OFFICER, "Mwanza", "password123"),
    ("officer.dodoma@health.go.tz", "Peter Mrema", Role.HEALTH_OFFICER, "Dodoma", "password123"),
    ("demo@health.go.tz", "Dr. Vivian", Role.ADMIN, None, "password123"),
]

# disease, cases, region, date, status (mirrors dashboard recentReports + submittedReports)
REPORTS = [
    ("Cholera", 95, "Dar es Salaam", "Ilala", "2026-04-14", ReportStatus.PENDING),
    ("Malaria", 312, "Mwanza", "Nyamagana", "2026-04-13", ReportStatus.REJECTED),
    ("Dengue", 47, "Arusha", "Arusha Urban", "2026-04-12", ReportStatus.APPROVED),
    ("COVID-19", 61, "Dodoma", "Dodoma Urban", "2026-04-11", ReportStatus.PENDING),
    ("Cholera", 42, "Dar es Salaam", "Ilala", "2026-04-09", ReportStatus.PENDING),
    ("Dengue", 17, "Arusha", "Arusha Urban", "2026-04-07", ReportStatus.APPROVED),
    ("Malaria", 58, "Mwanza", "Nyamagana", "2026-04-05", ReportStatus.REJECTED),
    # extra rows to populate the case-trend chart
    ("Malaria", 325, "Dar es Salaam", "Kinondoni", "2026-03-16", ReportStatus.APPROVED),
    ("Malaria", 388, "Dar es Salaam", "Kinondoni", "2026-03-21", ReportStatus.APPROVED),
    ("Malaria", 420, "Dar es Salaam", "Ilala", "2026-03-26", ReportStatus.APPROVED),
    ("Cholera", 514, "Dar es Salaam", "Ilala", "2026-03-31", ReportStatus.APPROVED),
    ("Cholera", 490, "Dar es Salaam", "Kinondoni", "2026-04-05", ReportStatus.APPROVED),
]

OUTBREAKS = [
    ("Cholera", "Dar es Salaam", RiskLevel.CRITICAL, 31),
    ("Malaria", "Mwanza", RiskLevel.HIGH, 24),
    ("Dengue", "Arusha", RiskLevel.MEDIUM, 14),
    ("COVID-19", "Dodoma", RiskLevel.LOW, 7),
]

NOTIFICATIONS = [
    ("Spike detected in Dar es Salaam", Severity.CRITICAL, "Dar es Salaam"),
    ("New report submitted by Arusha district", Severity.WARNING, "Arusha"),
    ("Malaria trend stabilizing in Mwanza", Severity.NORMAL, "Mwanza"),
]


class Command(BaseCommand):
    help = "Seed the database with demo data matching the dashboard."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Seeding regions...")
        regions = {}
        for name, x, y, st in REGIONS:
            regions[name], _ = Region.objects.update_or_create(
                name=name, defaults={"map_x": x, "map_y": y, "status": st}
            )

        self.stdout.write("Seeding districts...")
        districts = {}
        for region_name, names in DISTRICTS.items():
            for d in names:
                obj, _ = District.objects.get_or_create(
                    name=d, region=regions[region_name]
                )
                districts[d] = obj

        self.stdout.write("Seeding diseases...")
        diseases = {}
        for name in DISEASES:
            diseases[name], _ = Disease.objects.get_or_create(name=name)

        self.stdout.write("Seeding users...")
        users = {}
        for email, name, role, region_name, password in USERS:
            user, _ = User.objects.update_or_create(
                email=email,
                defaults={
                    "full_name": name,
                    "role": role,
                    "region": regions.get(region_name) if region_name else None,
                    "is_staff": role == Role.ADMIN,
                    "is_superuser": email == "admin@health.go.tz",
                },
            )
            user.set_password(password)
            user.save()
            users[email] = user

        self.stdout.write("Seeding reports...")
        Report.objects.all().delete()
        cmo = users["cmo.dar@health.go.tz"]
        for disease, cases, region_name, district_name, d, st in REPORTS:
            Report.objects.create(
                disease=diseases[disease],
                cases=cases,
                symptoms="Cluster of cases reported with characteristic symptoms.",
                region=regions[region_name],
                district=districts.get(district_name),
                date=date.fromisoformat(d),
                status=st,
                submitted_by=cmo,
            )

        self.stdout.write("Seeding outbreaks...")
        for disease, region_name, level, trend in OUTBREAKS:
            Outbreak.objects.update_or_create(
                disease=diseases[disease],
                region=regions[region_name],
                defaults={"level": level, "weekly_trend": trend, "is_active": True},
            )

        self.stdout.write("Seeding notifications...")
        Notification.objects.all().delete()
        for title, severity, region_name in NOTIFICATIONS:
            Notification.objects.create(
                title=title,
                severity=severity,
                region=regions.get(region_name),
            )

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        self.stdout.write("Login credentials (password: password123):")
        for email, name, role, region_name, _ in USERS:
            self.stdout.write(f"  - {email} ({role}{', ' + region_name if region_name else ''})")
