from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    Disease,
    District,
    Notification,
    Outbreak,
    Region,
    Report,
    ReportStatus,
    Role,
)

User = get_user_model()


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = ["id", "name", "map_x", "map_y", "status"]


class DistrictSerializer(serializers.ModelSerializer):
    region = serializers.SlugRelatedField(slug_field="name", read_only=True)

    class Meta:
        model = District
        fields = ["id", "name", "region"]


class DiseaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Disease
        fields = ["id", "name"]


class UserSerializer(serializers.ModelSerializer):
    region = serializers.SlugRelatedField(
        slug_field="name", queryset=Region.objects.all(), allow_null=True, required=False
    )
    name = serializers.CharField(source="full_name", required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, required=False, min_length=6)

    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "region", "password", "is_active"]

    def validate(self, attrs):
        role = attrs.get("role", getattr(self.instance, "role", None))
        region = attrs.get("region", getattr(self.instance, "region", None))
        if role and role != Role.ADMIN and region is None:
            raise serializers.ValidationError(
                {"region": "A region is required for CMO and Health Officer accounts."}
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password", None) or "password123"
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class LoginSerializer(TokenObtainPairSerializer):
    """JWT login that also returns the authenticated user's profile."""

    role = serializers.CharField(required=False, write_only=True)

    def validate(self, attrs):
        data = super().validate(attrs)
        expected_role = self.initial_data.get("role")
        if expected_role and self.user.role != expected_role:
            raise serializers.ValidationError(
                {"role": f"This account is registered as {self.user.role}, not {expected_role}."}
            )
        data["user"] = UserSerializer(self.user).data
        return data


class ReportSerializer(serializers.ModelSerializer):
    disease = serializers.SlugRelatedField(
        slug_field="name", queryset=Disease.objects.all()
    )
    region = serializers.SlugRelatedField(
        slug_field="name", queryset=Region.objects.all(), required=False
    )
    district = serializers.SlugRelatedField(
        slug_field="name", queryset=District.objects.all(), required=False, allow_null=True
    )
    submitted_by = serializers.CharField(source="submitted_by.full_name", read_only=True)

    class Meta:
        model = Report
        fields = [
            "id",
            "disease",
            "cases",
            "symptoms",
            "region",
            "district",
            "date",
            "status",
            "image",
            "submitted_by",
            "created_at",
        ]
        read_only_fields = ["status", "submitted_by", "created_at"]


class ReportStatusSerializer(serializers.ModelSerializer):
    """Admin-only status transition for a report."""

    class Meta:
        model = Report
        fields = ["status"]

    def validate_status(self, value):
        if value not in ReportStatus.values:
            raise serializers.ValidationError("Invalid status.")
        return value


class OutbreakSerializer(serializers.ModelSerializer):
    disease = serializers.SlugRelatedField(
        slug_field="name", queryset=Disease.objects.all()
    )
    region = serializers.SlugRelatedField(
        slug_field="name", queryset=Region.objects.all()
    )

    class Meta:
        model = Outbreak
        fields = ["id", "disease", "region", "level", "weekly_trend", "is_active"]


class NotificationSerializer(serializers.ModelSerializer):
    region = serializers.SlugRelatedField(slug_field="name", read_only=True)

    class Meta:
        model = Notification
        fields = ["id", "title", "message", "severity", "region", "is_read", "created_at"]
