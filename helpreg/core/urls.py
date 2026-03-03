from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuditLogViewSet,
    CategoryAccessViewSet,
    CategoryViewSet,
    HealthViewSet,
    ParticipantStatusViewSet,
    ParticipantViewSet,
    ReportScheduleViewSet,
    ReportViewSet,
    GeneratedReportViewSet, ReportAccessViewSet, UserViewSet
)

router = DefaultRouter()
router.register(r"health", HealthViewSet, basename="health")
router.register(r'users', UserViewSet, basename='user')
router.register(r"categories", CategoryViewSet)
router.register(r"statuses", ParticipantStatusViewSet)
router.register(r"participants", ParticipantViewSet, basename="participant")
router.register(r"reports", ReportViewSet, basename="report")
router.register(r'report-access', ReportAccessViewSet, basename='report-access')
# router.register(r"report-schedules", ReportScheduleViewSet)
router.register(r"audit-logs", AuditLogViewSet)
router.register(r'schedules', ReportScheduleViewSet, basename='schedule')
router.register(r"category-access", CategoryAccessViewSet)
router.register(r"generated-reports", GeneratedReportViewSet, basename="generatedreport")

urlpatterns = [
    path("", include(router.urls)),
]