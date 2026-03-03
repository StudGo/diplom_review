from django.contrib.auth.models import User
from django.db import models
from django.conf import settings
from simple_history.models import HistoricalRecords

class Category(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class ParticipantStatus(models.Model):
    code = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=200)

    def __str__(self):
        return f"{self.code} ({self.title})"

class Participant(models.Model):
    first_name = models.CharField(max_length=120)
    last_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True, default="")
    region = models.CharField(max_length=120, blank=True, default="")

    status = models.ForeignKey(ParticipantStatus, on_delete=models.PROTECT, related_name="participants")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="participants")

    custom_fields = models.JSONField(default=dict, blank=True)

    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["region"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_deleted"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['email'],
                condition=models.Q(is_deleted=False),
                name='unique_active_participant_email'
            )
        ]

    def __str__(self):
        return f"{self.last_name} {self.first_name} <{self.email}>"

class CategoryAccess(models.Model):
    ACCESS_READ = "READ"
    ACCESS_WRITE = "WRITE"
    ACCESS_DELETE = "DELETE"

    ACCESS_CHOICES = [
        (ACCESS_READ, "Read"),
        (ACCESS_WRITE, "Write"),
        (ACCESS_DELETE, "Delete"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="category_access")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="user_access")
    access_level = models.CharField(max_length=10, choices=ACCESS_CHOICES, default=ACCESS_READ)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "category")

class Report(models.Model):
    TYPE_BUILTIN = "BUILT_IN"
    TYPE_CUSTOM = "CUSTOM"
    TYPE_DYNAMIC = "DYNAMIC"
    TYPE_CHOICES = [
        (TYPE_BUILTIN, "Built-in"),
        (TYPE_CUSTOM, "Custom"),
        (TYPE_DYNAMIC, "Dynamic")
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    report_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_CUSTOM)

    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    definition = models.JSONField(default=dict, blank=True)

    is_hidden = models.BooleanField(default=False, verbose_name="Скрыт из общего списка")
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class ReportAccess(models.Model):
    ACCESS_CHOICES = [
        ('READ', 'Чтение'),
        ('WRITE', 'Чтение и Запись'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="report_accesses", verbose_name="Пользователь")
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="accesses", verbose_name="Реестр")
    access_level = models.CharField(max_length=10, choices=ACCESS_CHOICES, default='READ', verbose_name="Уровень доступа")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'report')
        verbose_name = "Доступ к реестру"
        verbose_name_plural = "Доступы к реестрам"

class ReportDataRow(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="data_rows")
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["report", "created_at"]),
        ]

class GeneratedReport(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="generated_files")
    file = models.FileField(upload_to="exports/%Y/%m/%d/")
    format_type = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

class ReportSchedule(models.Model):
    SCHED_ONCE = "ONCE"
    SCHED_DAILY = "DAILY"
    SCHED_WEEKLY = "WEEKLY"
    SCHED_MONTHLY = "MONTHLY"
    SCHED_CHOICES = [
        (SCHED_ONCE, "Once"),
        (SCHED_DAILY, "Daily"),
        (SCHED_WEEKLY, "Weekly"),
        (SCHED_MONTHLY, "Monthly"),
    ]

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="schedules")
    schedule_type = models.CharField(max_length=10, choices=SCHED_CHOICES, default=SCHED_WEEKLY)
    cron = models.CharField(max_length=120, blank=True, default="")
    recipient_emails = models.JSONField(default=list, blank=True)
    export_format = models.CharField(max_length=10, default="xlsx")
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    last_run_at = models.DateTimeField(null=True, blank=True)

class AuditLog(models.Model):
    operation_type = models.CharField(max_length=20)
    object_type = models.CharField(max_length=100, blank=True, default="")
    object_id = models.CharField(max_length=100, blank=True, default="")

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.CharField(max_length=45, blank=True, default="")
    user_agent = models.TextField(blank=True, default="")

    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)

    status = models.CharField(max_length=20, default="SUCCESS")
    error_message = models.TextField(blank=True, default="")

    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["timestamp"]),
            models.Index(fields=["operation_type"]),
            models.Index(fields=["object_type"]),
        ]