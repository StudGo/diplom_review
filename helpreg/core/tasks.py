import csv
import io
import json
from datetime import timedelta

from celery import shared_task
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.utils import timezone
from django.conf import settings
from .models import GeneratedReport, ReportDataRow, Participant, ReportSchedule


@shared_task
def generate_report_task(generated_report_id, email=None):
    try:
        gen_report = GeneratedReport.objects.get(id=generated_report_id)
        report = gen_report.report
        format_type = gen_report.format_type.lower()

        data_list = []
        headers = []

        if report.report_type == 'DYNAMIC':
            # Читаем структуру колонок из конфигурации отчета
            columns = report.definition.get('columns', [])
            headers = [col.get('label', col.get('key', '')) for col in columns]
            keys = [col.get('key', '') for col in columns]

            rows = ReportDataRow.objects.filter(report=report).order_by('-created_at')
            for row in rows:
                data_list.append([row.data.get(k, '') for k in keys])

        else:
            # Статический системный отчет (реестр Participants)
            headers = ['Имя', 'Фамилия', 'Email', 'Телефон', 'Регион', 'Статус', 'Категория']
            participants = Participant.objects.filter(is_deleted=False)
            for p in participants:
                data_list.append([
                    p.first_name,
                    p.last_name,
                    p.email,
                    p.phone or '',
                    p.region or '',
                    p.status.title if p.status else '',
                    p.category.name if p.category else ''
                ])

        # Формирование файла (CSV или Excel)
        file_content = None
        file_ext = ''
        mime_type = ''

        if format_type == 'csv':
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(headers)
            writer.writerows(data_list)
            file_content = output.getvalue().encode(
                'utf-8-sig')  # для корректного отображения кириллицы в Excel
            file_ext = 'csv'
            mime_type = 'text/csv'

        elif format_type == 'excel':
            try:
                import openpyxl
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Реестр"
                ws.append(headers)
                for row_data in data_list:
                    # Преобразуем в строки чтобы openpyxl не упал
                    clean_row = [str(cell) if isinstance(cell, (list, dict)) else cell for cell in row_data]
                    ws.append(clean_row)
                output = io.BytesIO()
                wb.save(output)
                file_content = output.getvalue()
                file_ext = 'xlsx'
                mime_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            except ImportError:
                # если openpyxl не установлен
                gen_report.status = 'error'
                gen_report.save()
                return "Ошибка: Не установлена библиотека openpyxl для генерации Excel"
        else:
            file_content = b"PDF export is in development. Please use CSV or Excel."
            file_ext = 'pdf'
            mime_type = 'application/pdf'

        # Сохранение файла в БД и файловую систему
        file_name = f"report_{report.id}_{gen_report.id}.{file_ext}"
        gen_report.file.save(file_name, ContentFile(file_content))
        gen_report.status = 'completed'
        gen_report.save()

        # Отправка Email
        if email:
            try:
                subject = f"HELPREG: Готовый отчет «{report.name}»"
                body = "Ваш отчет был успешно сгенерирован системой.\n\nФайл находится во вложении."
                from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@helpreg.local')

                msg = EmailMessage(subject, body, from_email, [email])
                msg.attach(file_name, file_content, mime_type)
                msg.send(fail_silently=False)
            except Exception as e:
                # Ошибка отправки почты не должна ломать сохранение самого отчета
                print(f"[Celery] Ошибка отправки Email на {email}: {str(e)}")

        return f"Отчет {gen_report.id} успешно сгенерирован."

    except Exception as e:
        gen_report = GeneratedReport.objects.filter(id=generated_report_id).first()
        if gen_report:
            gen_report.status = 'error'
            gen_report.save()
        raise e


@shared_task
def process_scheduled_reports():
    schedules = ReportSchedule.objects.filter(is_active=True)
    now = timezone.now()
    processed_count = 0

    for schedule in schedules:
        run_needed = False

        # Если расписание еще ни разу не запускалось
        if not schedule.last_run_at:
            run_needed = True
        else:
            delta = now - schedule.last_run_at
            stype = schedule.schedule_type.lower()

            if stype == 'daily' and delta >= timedelta(days=1):
                run_needed = True
            elif stype == 'weekly' and delta >= timedelta(weeks=1):
                run_needed = True
            elif stype == 'monthly' and delta >= timedelta(days=30):
                run_needed = True

        if run_needed:
            try:
                # Создаем пустую запись в архиве
                gen_report = GeneratedReport.objects.create(
                    report=schedule.report,
                    format_type='excel',
                )

                # Ставим задачу на генерацию и отправку на почты из расписания
                generate_report_task.delay(gen_report.id, schedule.recipient_emails)

                # Обновляем метку времени последнего запуска
                schedule.last_run_at = now
                schedule.save()
                processed_count += 1
            except Exception as e:
                print(f"[Celery Beat] Ошибка запуска расписания {schedule.id}: {str(e)}")

    return f"Проверено расписаний. Запущено задач: {processed_count}"