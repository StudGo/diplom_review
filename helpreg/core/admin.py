from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import (
    Category,
    ParticipantStatus,
    Participant,
    CategoryAccess,
    Report,
    ReportDataRow,
    GeneratedReport,
    ReportSchedule,
    AuditLog, ReportAccess,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name", "description")
    ordering = ("name",)


@admin.register(ParticipantStatus)
class ParticipantStatusAdmin(admin.ModelAdmin):
    list_display = ("code", "title")
    search_fields = ("code", "title")
    ordering = ("code",)


@admin.register(Participant)
class ParticipantAdmin(SimpleHistoryAdmin):
    list_display = ("first_name", "last_name", "email", "phone", "status", "category", "region", "is_deleted",
                    "created_at")
    list_filter = ("is_deleted", "status", "category", "region", "created_at")
    search_fields = ("first_name", "last_name", "email", "phone")
    ordering = ("-created_at",)
    readonly_fields = ("deleted_at", "created_at", "updated_at")

    fieldsets = (
        ("Основные данные", {
            "fields": ("first_name", "last_name", "email", "phone", "region")
        }),
        ("Классификация", {
            "fields": ("status", "category")
        }),
        ("Дополнительно", {
            "fields": ("custom_fields",)
        }),
        ("Статус удаления", {
            "fields": ("is_deleted", "deleted_at")
        }),
        ("Временные метки", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


@admin.register(CategoryAccess)
class CategoryAccessAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "access_level", "assigned_at")
    list_filter = ("access_level", "category")
    search_fields = ("user__username", "user__email", "category__name")
    ordering = ("user", "category")
    autocomplete_fields = ("user", "category")


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("name", "report_type", "is_public", "created_by", "created_at")
    list_filter = ("report_type", "is_public", "created_at")
    search_fields = ("name", "description", "created_by__username")
    ordering = ("-created_at",)


@admin.register(ReportAccess)
class ReportAccessAdmin(admin.ModelAdmin):
    list_display = ("user", "report", "access_level", "assigned_at")
    list_filter = ("access_level", "report")
    search_fields = ("user__username", "report__name")
    autocomplete_fields = ("user", "report")


@admin.register(ReportDataRow)
class ReportDataRowAdmin(admin.ModelAdmin):
    list_display = ("id", "report", "created_at")
    list_filter = ("report", "created_at")
    search_fields = ("report__name",)
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)


@admin.register(GeneratedReport)
class GeneratedReportAdmin(admin.ModelAdmin):
    list_display = ("id", "report", "format_type", "created_at")
    list_filter = ("format_type", "created_at")
    search_fields = ("report__name",)
    ordering = ("-created_at",)

    # Сгенерированные файлы не должны редактироваться вручную
    def get_readonly_fields(self, request, obj=None):
        if obj:  # При редактировании
            return ("report", "file", "format_type", "created_at")
        return ("created_at",)


@admin.register(ReportSchedule)
class ReportScheduleAdmin(admin.ModelAdmin):
    list_display = ("report", "schedule_type", "is_active", "last_run_at", "created_at")
    list_filter = ("schedule_type", "is_active")
    search_fields = ("report__name", "recipient_emails")
    ordering = ("-created_at",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "user", "operation_type", "object_type", "status")
    list_filter = ("operation_type", "object_type", "status", "timestamp")
    search_fields = ("user__username", "ip_address", "object_id", "error_message")
    ordering = ("-timestamp",)

    # Полная блокировка изменений для логов аудита
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
