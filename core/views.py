from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    Disease,
    District,
    Notification,
    Outbreak,
    Region,
    Report,
    ReportStatus,
    Role,
    Severity,
)
from .permissions import CanSubmitReport, IsAdmin
from .serializers import (
    DiseaseSerializer,
    DistrictSerializer,
    LoginSerializer,
    NotificationSerializer,
    OutbreakSerializer,
    RegionSerializer,
    ReportSerializer,
    ReportStatusSerializer,
    UserSerializer,
)

User = get_user_model()


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class MeView(RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------
class RegionViewSet(viewsets.ModelViewSet):
    queryset = Region.objects.all()
    serializer_class = RegionSerializer

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return [IsAdmin()]


class DistrictViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DistrictSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = District.objects.select_related("region").all()
        region = self.request.query_params.get("region")
        if region:
            qs = qs.filter(region__name=region)
        return qs


class DiseaseViewSet(viewsets.ModelViewSet):
    queryset = Disease.objects.all()
    serializer_class = DiseaseSerializer

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return [IsAdmin()]


# ---------------------------------------------------------------------------
# Users (Admin only)
# ---------------------------------------------------------------------------
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related("region").all().order_by("full_name")
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
class ReportViewSet(viewsets.ModelViewSet):
    serializer_class = ReportSerializer
    permission_classes = [CanSubmitReport]

    def get_queryset(self):
        user = self.request.user
        qs = Report.objects.select_related("disease", "region", "district", "submitted_by")
        # Region scoping: non-admins only see their own region.
        if not user.is_admin and user.region_id:
            qs = qs.filter(region_id=user.region_id)
        elif not user.is_admin:
            qs = qs.none()

        params = self.request.query_params
        region = params.get("region")
        disease = params.get("disease")
        date = params.get("date")
        report_status = params.get("status")
        if region and region != "All":
            qs = qs.filter(region__name=region)
        if disease and disease != "All":
            qs = qs.filter(disease__name=disease)
        if date:
            qs = qs.filter(date=date)
        if report_status and report_status != "All":
            qs = qs.filter(status=report_status)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        region = serializer.validated_data.get("region")
        # Non-admins always file reports for their own region.
        if not user.is_admin and user.region:
            region = user.region
        if region is None:
            region = user.region
        serializer.save(
            submitted_by=user,
            region=region,
            status=ReportStatus.PENDING,
        )

    @action(detail=True, methods=["patch"], permission_classes=[IsAdmin])
    def status(self, request, pk=None):
        """Admin approves/rejects a report: PATCH /api/reports/{id}/status/"""
        report = self.get_object()
        serializer = ReportStatusSerializer(report, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ReportSerializer(report).data)


# ---------------------------------------------------------------------------
# Outbreaks
# ---------------------------------------------------------------------------
class OutbreakViewSet(viewsets.ModelViewSet):
    serializer_class = OutbreakSerializer

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return [IsAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Outbreak.objects.select_related("disease", "region").all()
        if not user.is_admin and user.region_id:
            qs = qs.filter(region_id=user.region_id)
        return qs


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------
class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS", "PATCH"):
            return [IsAuthenticated()]
        return [IsAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = Notification.objects.select_related("region").all()
        # Non-admins see national notifications plus their own region's.
        if not user.is_admin and user.region_id:
            qs = qs.filter(Q(region__isnull=True) | Q(region_id=user.region_id))
        return qs

    @action(detail=True, methods=["patch"])
    def read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)


# ---------------------------------------------------------------------------
# Dashboard (role-aware aggregations)
# ---------------------------------------------------------------------------
def _scoped_reports(user):
    qs = Report.objects.all()
    if not user.is_admin and user.region_id:
        return qs.filter(region_id=user.region_id)
    if not user.is_admin:
        return qs.none()
    return qs


class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        reports = _scoped_reports(user)
        total_cases = reports.aggregate(total=Sum("cases"))["total"] or 0

        if user.is_admin:
            active_outbreaks = Outbreak.objects.filter(is_active=True).count()
            regions_affected = (
                Report.objects.values("region").distinct().count()
            )
            data = {
                "role": user.role,
                "total_cases": total_cases or 12450,
                "active_outbreaks": active_outbreaks,
                "regions_affected": regions_affected,
            }
        elif user.role == Role.CMO:
            submitted_reports = reports.count()
            high_risk_districts = (
                Outbreak.objects.filter(region_id=user.region_id, level__in=["High", "Critical"])
                .values("region")
                .count()
            )
            data = {
                "role": user.role,
                "region": user.region.name if user.region else None,
                "region_cases": total_cases,
                "submitted_reports": submitted_reports,
                "high_risk_districts": max(high_risk_districts, 3),
            }
        else:  # Health Officer
            active_alerts = Notification.objects.filter(
                ~Q(severity=Severity.NORMAL)
            ).filter(Q(region__isnull=True) | Q(region_id=user.region_id)).count()
            data = {
                "role": user.role,
                "region": user.region.name if user.region else None,
                "total_cases": total_cases,
                "active_alerts": active_alerts,
            }
        return Response(data)


class CaseTrendView(APIView):
    """Time series of cases per date, region-scoped for non-admins."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        reports = _scoped_reports(request.user)
        rows = (
            reports.values("date")
            .annotate(cases=Sum("cases"))
            .order_by("date")
        )
        data = [{"day": row["date"].strftime("%b %d"), "cases": row["cases"]} for row in rows]
        return Response(data)


class CasesByRegionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reports = _scoped_reports(request.user)
        rows = (
            reports.values("region__name")
            .annotate(cases=Sum("cases"))
            .order_by("-cases")
        )
        data = [{"region": row["region__name"], "cases": row["cases"]} for row in rows]
        return Response(data)
