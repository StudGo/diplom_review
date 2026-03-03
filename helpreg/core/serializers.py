from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import AuditLog, Category, CategoryAccess, Participant, ParticipantStatus, Report, ReportSchedule, \
    ReportDataRow, GeneratedReport, ReportAccess

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description", "created_at"]


class ParticipantStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParticipantStatus
        fields = ["id", "code", "title"]


class ParticipantSerializer(serializers.ModelSerializer):
    status = serializers.SlugRelatedField(slug_field="code", queryset=ParticipantStatus.objects.all())
    category = serializers.SlugRelatedField(slug_field="name", queryset=Category.objects.all())

    class Meta:
        model = Participant
        fields = [
            "id", "first_name", "last_name", "email", "phone", "region",
            "status", "category", "custom_fields",
            "is_deleted", "deleted_at", "created_at", "updated_at",
        ]
        read_only_fields = ["is_deleted", "deleted_at", "created_at", "updated_at"]


class ReportSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    can_manage = serializers.SerializerMethodField()
    can_edit_data = serializers.SerializerMethodField()
    class Meta:
        model = Report
        fields = [
            'id', 'name', 'description', 'report_type', 'is_public', 'is_hidden',
            'definition', 'created_by', 'created_by_name', 'created_at',
            'can_manage', 'can_edit_data'
        ]
        read_only_fields = ["created_by", "created_at"]

    def get_can_manage(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        user = request.user
        return bool(user.is_staff or user.is_superuser or obj.created_by == user)

    def get_can_edit_data(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        user = request.user
        if user.is_staff or user.is_superuser or obj.created_by == user:
            return True
        return obj.accesses.filter(user=user, access_level='WRITE').exists()


class ReportDataRowSerializer(serializers.ModelSerializer):
    login = serializers.CharField(source='created_by.username', read_only=True)
    class Meta:
        model = ReportDataRow
        fields = ["id", "report", "data", "created_at", "created_by", "login"]
        read_only_fields = ["id", "report", "created_at", "created_by"]


class GeneratedReportSerializer(serializers.ModelSerializer):
    report_name = serializers.CharField(source='report.name', read_only=True)

    class Meta:
        model = GeneratedReport
        fields = ["id", "report", "report_name", "file", "format_type", "created_at"]
        read_only_fields = ["report", "file", "format_type", "created_at"]


class ReportScheduleSerializer(serializers.ModelSerializer):
    report_name = serializers.CharField(source='report.name', read_only=True)
    class Meta:
        model = ReportSchedule
        fields = ["id", "report", "report_name", "schedule_type", "cron", "recipient_emails", "export_format", "is_active",
                  "created_at", "last_run_at"]
        read_only_fields = ["created_at", "last_run_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="username", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id", "timestamp", "user", "operation_type", "object_type", "object_id",
            "ip_address", "user_agent", "old_value", "new_value", "status", "error_message"
        ]


class CategoryAccessSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="username", queryset=User.objects.all())
    category = serializers.SlugRelatedField(slug_field="name", queryset=Category.objects.all())

    class Meta:
        model = CategoryAccess
        fields = ["id", "user", "category", "access_level", "assigned_at"]
        read_only_fields = ["assigned_at"]


class ReportAccessSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    report_name = serializers.CharField(source='report.name', read_only=True)

    class Meta:
        model = ReportAccess
        fields = ['id', 'user', 'username', 'report', 'report_name', 'access_level', 'assigned_at']
