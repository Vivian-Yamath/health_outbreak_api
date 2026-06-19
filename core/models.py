from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class Role(models.TextChoices):
    ADMIN = "Admin", "Admin"
    CMO = "CMO", "CMO"
    HEALTH_OFFICER = "Health Officer", "Health Officer"


class Severity(models.TextChoices):
    NORMAL = "Normal", "Normal"
    WARNING = "Warning", "Warning"
    CRITICAL = "Critical", "Critical"


class RiskLevel(models.TextChoices):
    LOW = "Low", "Low"
    MEDIUM = "Medium", "Medium"
    HIGH = "High", "High"
    CRITICAL = "Critical", "Critical"


class ReportStatus(models.TextChoices):
    PENDING = "Pending", "Pending"
    APPROVED = "Approved", "Approved"
    REJECTED = "Rejected", "Rejected"


class Region(models.Model):
    name = models.CharField(max_length=120, unique=True)
    # Relative coordinates (percent) used by the dashboard mock map view.
    map_x = models.PositiveSmallIntegerField(default=50)
    map_y = models.PositiveSmallIntegerField(default=50)
    status = models.CharField(
        max_length=10, choices=Severity.choices, default=Severity.NORMAL
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class District(models.Model):
    name = models.CharField(max_length=120)
    region = models.ForeignKey(
        Region, on_delete=models.CASCADE, related_name="districts"
    )

    class Meta:
        ordering = ["name"]
        unique_together = ("name", "region")

    def __str__(self):
        return f"{self.name} ({self.region.name})"


class Disease(models.Model):
    name = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", Role.ADMIN)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.HEALTH_OFFICER
    )
    # Admins have national scope, so region may be null.
    region = models.ForeignKey(
        Region,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.full_name or self.email

    @property
    def is_admin(self):
        return self.role == Role.ADMIN


class Report(models.Model):
    disease = models.ForeignKey(
        Disease, on_delete=models.PROTECT, related_name="reports"
    )
    cases = models.PositiveIntegerField(default=0)
    symptoms = models.TextField(blank=True)
    region = models.ForeignKey(
        Region, on_delete=models.PROTECT, related_name="reports"
    )
    district = models.ForeignKey(
        District,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports",
    )
    date = models.DateField()
    status = models.CharField(
        max_length=10, choices=ReportStatus.choices, default=ReportStatus.PENDING
    )
    image = models.ImageField(upload_to="reports/", null=True, blank=True)
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.disease} - {self.cases} ({self.region})"


class Outbreak(models.Model):
    disease = models.ForeignKey(
        Disease, on_delete=models.CASCADE, related_name="outbreaks"
    )
    region = models.ForeignKey(
        Region, on_delete=models.CASCADE, related_name="outbreaks"
    )
    level = models.CharField(
        max_length=10, choices=RiskLevel.choices, default=RiskLevel.LOW
    )
    weekly_trend = models.IntegerField(default=0, help_text="Weekly trend in percent")
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-weekly_trend"]
        unique_together = ("disease", "region")

    def __str__(self):
        return f"{self.disease} @ {self.region} ({self.level})"


class Notification(models.Model):
    title = models.CharField(max_length=255)
    message = models.TextField(blank=True)
    severity = models.CharField(
        max_length=10, choices=Severity.choices, default=Severity.NORMAL
    )
    # Null region => national / all-region notification.
    region = models.ForeignKey(
        Region,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
