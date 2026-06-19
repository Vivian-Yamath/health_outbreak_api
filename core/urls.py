from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CaseTrendView,
    CasesByRegionView,
    DashboardStatsView,
    DiseaseViewSet,
    DistrictViewSet,
    LoginView,
    MeView,
    NotificationViewSet,
    OutbreakViewSet,
    RegionViewSet,
    ReportViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("reports", ReportViewSet, basename="report")
router.register("outbreaks", OutbreakViewSet, basename="outbreak")
router.register("notifications", NotificationViewSet, basename="notification")
router.register("users", UserViewSet, basename="user")
router.register("regions", RegionViewSet, basename="region")
router.register("districts", DistrictViewSet, basename="district")
router.register("diseases", DiseaseViewSet, basename="disease")

urlpatterns = [
    # Auth
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    # Dashboard
    path("dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("dashboard/case-trend/", CaseTrendView.as_view(), name="case-trend"),
    path("dashboard/cases-by-region/", CasesByRegionView.as_view(), name="cases-by-region"),
    # Resources
    path("", include(router.urls)),
]
