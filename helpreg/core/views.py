import csv
import io
import openpyxl
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.http import HttpResponse, StreamingHttpResponse
from django.core.cache import cache
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import PermissionDenied
from rest_framework import serializers
from drf_spectacular.utils import extend_schema, inline_serializer

from .permissions import IsAdmin, IsAnalyst, ModeratorWriteOtherwiseReadOnly

from rest_framework import viewsets, permissions, status, filters
from django.db.models import Q
from .models import (
    Category, ParticipantStatus, Participant, CategoryAccess,
    Report, ReportAccess, ReportDataRow, GeneratedReport,
    ReportSchedule, AuditLog
)
from .serializers import (
    CategorySerializer, ParticipantStatusSerializer, ParticipantSerializer,
    CategoryAccessSerializer, ReportSerializer, ReportAccessSerializer,
    ReportDataRowSerializer, GeneratedReportSerializer,
    ReportScheduleSerializer, AuditLogSerializer, UserSerializer
)
from .filters import ParticipantFilter


class CsvImportSerializer(serializers.Serializer):
    file = serializers.FileField(help_text="Выберите CSV файл для импорта")


class ReportExportSerializer(serializers.Serializer):
    format = serializers.ChoiceField(
        choices=[("excel", "Excel"), ("csv", "CSV"), ("pdf", "PDF")],
        default="excel",
        help_text="Формат экспорта (excel, csv, pdf)"
    )
    email = serializers.EmailField(
        required=False,
        help_text="Email для отправки отчета (если пусто - отправится на email текущего пользователя)"
    )


class AddRowsSerializer(serializers.Serializer):
    rows = serializers.ListField(
        child=serializers.DictField(),
        help_text="Массив объектов с данными (например: [{'phone': '123', 'balance': 100, 'fio': 'Иванов'}])"
    )


class Echo:
    def write(self, value):
        return value


def _audit(request, operation_type: str, object_type: str = "", object_id: str = "", old=None, new=None,
           status_="SUCCESS", error=""):
    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        operation_type=operation_type,
        object_type=object_type,
        object_id=str(object_id),
        old_value=old,
        new_value=new,
        ip_address=request.META.get("REMOTE_ADDR", ""),
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
        status=status_,
        error_message=error,
    )


class HealthViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @extend_schema(
        responses=inline_serializer(
            name="HealthResponse",
            fields={
                "status": serializers.CharField(),
                "service": serializers.CharField(),
                "ts": serializers.CharField(),
            }
        )
    )
    def list(self, request):
        return Response({"status": "ok", "service": "helpreg", "ts": timezone.now().isoformat()})


User = get_user_model()


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all().order_by('username')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [IsAdmin]


class ParticipantStatusViewSet(viewsets.ModelViewSet):
    queryset = ParticipantStatus.objects.all().order_by("code")
    serializer_class = ParticipantStatusSerializer
    permission_classes = [IsAdmin]


class ParticipantViewSet(viewsets.ModelViewSet):
    serializer_class = ParticipantSerializer
    permission_classes = [ModeratorWriteOtherwiseReadOnly]
    filterset_class = ParticipantFilter

    def get_queryset(self):
        qs = Participant.objects.filter(is_deleted=False).order_by("-created_at")
        user = self.request.user
        if not user.is_authenticated:
            return qs.none()
        if user.is_superuser or user.groups.filter(name="admin").exists():
            return qs
        allowed_categories = CategoryAccess.objects.filter(user=user).values_list('category_id', flat=True)
        return qs.filter(category_id__in=allowed_categories)

    def _check_category_access(self, user, category, required_levels):
        if user.is_superuser or user.groups.filter(name="admin").exists():
            return True
        return CategoryAccess.objects.filter(user=user, category=category, access_level__in=required_levels).exists()

    def _invalidate_cache(self, participant_id=None):
        try:
            cache.incr('participant_cache_version')
        except ValueError:
            cache.set('participant_cache_version', 1)
        if participant_id:
            cache.delete(f'participant_{participant_id}')

    def list(self, request, *args, **kwargs):
        version = cache.get('participant_cache_version', 1)
        query_string = request.META.get('QUERY_STRING', '')
        cache_key = f"participants_list_v{version}_u{request.user.id}_{query_string}"

        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            response = self.get_paginated_response(serializer.data)
        else:
            serializer = self.get_serializer(queryset, many=True)
            response = Response(serializer.data)

        cache.set(cache_key, response.data, timeout=60 * 15)
        return response

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        cache_key = f'participant_{instance.id}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)
        serializer = self.get_serializer(instance)
        cache.set(cache_key, serializer.data, timeout=60 * 15)
        return Response(serializer.data)

    def perform_create(self, serializer):
        category = serializer.validated_data.get('category')
        if not self._check_category_access(self.request.user, category,
                                           [CategoryAccess.ACCESS_WRITE, CategoryAccess.ACCESS_DELETE]):
            raise PermissionDenied("У вас нет прав на создание участников в данной категории.")
        obj = serializer.save()
        self._invalidate_cache()
        cache.clear()
        _audit(self.request, "CREATE", "Participant", obj.id, old=None, new=serializer.data)

    def perform_update(self, serializer):
        category = serializer.validated_data.get('category', self.get_object().category)
        if not self._check_category_access(self.request.user, category,
                                           [CategoryAccess.ACCESS_WRITE, CategoryAccess.ACCESS_DELETE]):
            raise PermissionDenied("У вас нет прав на редактирование участников в данной категории.")
        old = ParticipantSerializer(self.get_object()).data
        obj = serializer.save()
        self._invalidate_cache(obj.id)
        cache.clear()
        _audit(self.request, "UPDATE", "Participant", obj.id, old=old, new=serializer.data)

    def perform_destroy(self, instance):
        if not self._check_category_access(self.request.user, instance.category, [CategoryAccess.ACCESS_DELETE]):
            raise PermissionDenied("У вас нет прав на удаление участников в данной категории.")
        old = ParticipantSerializer(instance).data
        instance.is_deleted = True
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["is_deleted", "deleted_at"])
        self._invalidate_cache(instance.id)
        cache.clear()
        _audit(self.request, "DELETE", "Participant", instance.id, old=old, new={"is_deleted": True})

    @action(detail=False, methods=["get"])
    def deleted(self, request):
        qs = Participant.objects.filter(is_deleted=True).order_by("-deleted_at")
        user = self.request.user
        if not (user.is_superuser or user.groups.filter(name="admin").exists()):
            allowed_categories = CategoryAccess.objects.filter(user=user).values_list('category_id', flat=True)
            qs = qs.filter(category_id__in=allowed_categories)
        ser = ParticipantSerializer(qs, many=True)
        return Response(ser.data)

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        try:
            obj = Participant.objects.get(pk=pk)
        except Participant.DoesNotExist:
            return Response({"detail": "Запись не найдена."}, status=status.HTTP_404_NOT_FOUND)
        if not self._check_category_access(self.request.user, obj.category,
                                           [CategoryAccess.ACCESS_WRITE, CategoryAccess.ACCESS_DELETE]):
            raise PermissionDenied("У вас нет прав на восстановление участников в данной категории.")
        old = ParticipantSerializer(obj).data
        obj.is_deleted = False
        obj.deleted_at = None
        obj.save(update_fields=["is_deleted", "deleted_at"])
        self._invalidate_cache(obj.id)
        ser = ParticipantSerializer(obj)
        _audit(request, "UPDATE", "Participant", obj.id, old=old, new=ser.data)
        cache.clear()
        return Response(ser.data)

    @extend_schema(request=CsvImportSerializer)
    @action(detail=False, methods=["post"], parser_classes=[MultiPartParser, FormParser],
            serializer_class=CsvImportSerializer)
    def import_csv(self, request):
        f = request.FILES.get("file")
        if not f:
            return Response({"status": "error", "message": "Файл не предоставлен"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            data = f.read().decode("utf-8")
            reader = csv.DictReader(io.StringIO(data))
        except Exception as e:
            return Response({"status": "error", "message": f"Ошибка чтения файла: {str(e)}"},
                            status=status.HTTP_400_BAD_REQUEST)

        participants_to_create = []
        try:
            with transaction.atomic():
                for row_num, row in enumerate(reader, start=1):
                    status_code = (row.get("status") or "ACTIVE").strip()
                    category_name = (row.get("category") or "Default").strip()
                    st, _ = ParticipantStatus.objects.get_or_create(code=status_code, defaults={"title": status_code})
                    cat, _ = Category.objects.get_or_create(name=category_name)

                    if not self._check_category_access(self.request.user, cat,
                                                       [CategoryAccess.ACCESS_WRITE, CategoryAccess.ACCESS_DELETE]):
                        raise PermissionDenied(f"У вас нет прав на импорт участников в категорию {cat.name}.")

                    participant = Participant(
                        first_name=(row.get("first_name") or "").strip(),
                        last_name=(row.get("last_name") or "").strip(),
                        email=(row.get("email") or "").strip(),
                        phone=(row.get("phone") or "").strip(),
                        region=(row.get("region") or "").strip(),
                        status=st, category=cat,
                    )
                    try:
                        participant.full_clean()
                    except ValidationError as e:
                        transaction.set_rollback(True)
                        error_msg = f"Ошибка валидации в строке {row_num}: {e.message_dict}"
                        _audit(request, "IMPORT", "Participant", "", old=None, new={"created": 0}, status_="FAILURE",
                               error=error_msg)
                        return Response({"status": "error", "message": error_msg}, status=status.HTTP_400_BAD_REQUEST)
                    participants_to_create.append(participant)
                Participant.objects.bulk_create(participants_to_create)
                created = len(participants_to_create)
                cache.clear()
        except PermissionDenied as e:
            _audit(request, "IMPORT", "Participant", "", old=None, new={"created": 0}, status_="FAILURE", error=str(e))
            return Response({"status": "error", "message": str(e)}, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            _audit(request, "IMPORT", "Participant", "", old=None, new={"created": 0}, status_="FAILURE", error=str(e))
            return Response({"status": "error", "message": f"Критическая ошибка при импорте: {str(e)}"},
                            status=status.HTTP_400_BAD_REQUEST)

        self._invalidate_cache()
        _audit(request, "IMPORT", "Participant", "", old=None, new={"created": created})
        return Response({"status": "success", "count": created}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def export_csv(self, request):
        qs = self.filter_queryset(self.get_queryset())

        def row_generator():
            pseudo_buffer = Echo()
            writer = csv.writer(pseudo_buffer)
            yield writer.writerow(
                ['ID', 'Имя', 'Фамилия', 'Email', 'Телефон', 'Регион', 'Статус', 'Категория', 'Дата регистрации'])
            for p in qs:
                yield writer.writerow(
                    [p.id, p.first_name, p.last_name, p.email, p.phone, p.region, p.status.code, p.category.name,
                     p.created_at.strftime("%Y-%m-%d %H:%M:%S")])

        response = StreamingHttpResponse(row_generator(), content_type="text/csv")
        response['Content-Disposition'] = 'attachment; filename="participants.csv"'
        _audit(request, "EXPORT_CSV", "Participant", "", old=None, new={"exported_count": qs.count()})
        return response

    @action(detail=False, methods=["get"])
    def export_excel(self, request):
        try:
            qs = self.filter_queryset(self.get_queryset())
            workbook = openpyxl.Workbook()
            worksheet = workbook.active
            worksheet.title = "Участники"
            worksheet.append(
                ['ID', 'Имя', 'Фамилия', 'Email', 'Телефон', 'Регион', 'Статус', 'Категория', 'Дата регистрации'])
            for p in qs:
                worksheet.append(
                    [p.id, p.first_name, p.last_name, p.email, p.phone, p.region, p.status.code, p.category.name,
                     p.created_at.replace(tzinfo=None)])
            virtual_workbook = io.BytesIO()
            workbook.save(virtual_workbook)
            virtual_workbook.seek(0)
            response = HttpResponse(virtual_workbook.read(),
                                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename="participants.xlsx"'
            _audit(request, "EXPORT_EXCEL", "Participant", "", old=None, new={"exported_count": qs.count()})
            return response
        except Exception as e:
            _audit(request, "EXPORT_EXCEL", "Participant", "", old=None, new={"exported_count": 0}, status_="FAILURE",
                   error=str(e))
            return Response({"status": "error", "message": f"Ошибка генерации Excel: {str(e)}"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ReportViewSet(viewsets.ModelViewSet):
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name']

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return Report.objects.all().order_by('-created_at')

        return Report.objects.filter(
            Q(created_by=user) |
            Q(accesses__user=user) |
            Q(is_public=True, is_hidden=False)
        ).distinct().order_by('-created_at')

    def perform_create(self, serializer):
        try:
            serializer.save(created_by=self.request.user)
            cache.clear()
        except Exception as e:
            raise serializers.ValidationError({"detail": f"Ошибка сохранения реестра: {str(e)}"})

    def perform_update(self, serializer):
        serializer.save()
        cache.clear()

    @action(detail=True, methods=['post'])
    def add_rows(self, request, pk=None):
        report = self.get_object()

        if not (request.user.is_staff or report.created_by == request.user or
                ReportAccess.objects.filter(report=report, user=request.user, access_level='WRITE').exists()):
            return Response({"detail": "Нет прав на запись в этот реестр."}, status=status.HTTP_403_FORBIDDEN)

        rows_data = request.data.get('rows', [])
        if not isinstance(rows_data, list):
            return Response({"detail": "Ожидается массив объектов 'rows'"}, status=status.HTTP_400_BAD_REQUEST)

        created_rows = []
        try:
            for row in rows_data:
                obj = ReportDataRow.objects.create(report=report, data=row, created_by=request.user)
                created_rows.append(obj)
            cache.clear()
            return Response({"detail": f"Успешно добавлено {len(created_rows)} строк."}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"detail": f"Ошибка при добавлении строк: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def fetch_data(self, request, pk=None):
        report = self.get_object()
        rows = ReportDataRow.objects.filter(report=report).order_by('-created_at')

        page = self.paginate_queryset(rows)
        cache_key = f"report_data_report_{pk}_page_{page}"
        cached_data = cache.get(cache_key)

        if cached_data is not None:
            return Response(cached_data)
        if page is not None:
            serializer = ReportDataRowSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ReportDataRowSerializer(rows, many=True)
        cache.set(cache_key, serializer.data, timeout=60 * 15)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def export_async(self, request, pk=None):
        report = self.get_object()
        format_type = request.data.get('format', 'excel')
        email = request.data.get('email', None)

        try:

            generated_report = GeneratedReport.objects.create(
                report=report,
                format_type=format_type,
            )

            from .tasks import generate_report_task
            generate_report_task.delay(generated_report.id, email)

            msg = "Задание на генерацию отправлено в очередь."
            if email:
                msg += f" Результат будет выслан на {email}."

            return Response({"detail": msg, "task_id": generated_report.id}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({"detail": f"Ошибка инициализации экспорта: {str(e)}"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ReportAccessViewSet(viewsets.ModelViewSet):
    queryset = ReportAccess.objects.all()
    serializer_class = ReportAccessSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return ReportAccess.objects.all()
        # Пользователь видит только доступы к своим реестрам
        return ReportAccess.objects.filter(report__created_by=user)


class GeneratedReportViewSet(viewsets.ReadOnlyModelViewSet):
    """Просмотр и скачивание ранее сгенерированных отчетов"""
    serializer_class = GeneratedReportSerializer
    permission_classes = [IsAnalyst]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return GeneratedReport.objects.none()
        if user.is_superuser or user.groups.filter(name="admin").exists():
            return GeneratedReport.objects.all().order_by("-created_at")

        # Пользователи видят файлы только от тех отчетов, которые они могут просматривать
        return GeneratedReport.objects.filter(Q(report__created_by=user) | Q(report__is_public=True)).order_by(
            "-created_at")


class ReportScheduleViewSet(viewsets.ModelViewSet):
    queryset = ReportSchedule.objects.all().order_by("-created_at")
    serializer_class = ReportScheduleSerializer
    permission_classes = [IsAdmin]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all().order_by("-timestamp")
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdmin]
    filterset_fields = ["operation_type", "object_type", "status", "user__username"]


class CategoryAccessViewSet(viewsets.ModelViewSet):
    queryset = CategoryAccess.objects.select_related("user", "category").all()
    serializer_class = CategoryAccessSerializer
    permission_classes = [IsAdmin]
