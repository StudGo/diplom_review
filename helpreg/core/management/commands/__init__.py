from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from core.models import Category, ParticipantStatus

class Command(BaseCommand):
    help = "Seed initial data for HELPREG"

    def handle(self, *args, **options):
        for g in ["admin", "moderator", "analyst", "user"]:
            Group.objects.get_or_create(name=g)

        ParticipantStatus.objects.get_or_create(code="ACTIVE", defaults={"title": "Активный"})
        ParticipantStatus.objects.get_or_create(code="INACTIVE", defaults={"title": "Неактивный"})
        ParticipantStatus.objects.get_or_create(code="VERIFIED", defaults={"title": "Подтвержденный"})

        Category.objects.get_or_create(name="Default", defaults={"description": "Категория по умолчанию"})

        self.stdout.write(self.style.SUCCESS("Seed data created/updated"))
