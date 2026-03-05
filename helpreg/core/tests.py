from django.test import TestCase

# Create your tests here.
from django.contrib.auth import get_user_model
from core.models import Participant, Category, ParticipantStatus  # Замените core на название вашего app

User = get_user_model()


class ParticipantTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='admin', password='testpassword123')
        self.category = Category.objects.create(name='IT-специалисты', description='Тестовая категория')
        self.status = ParticipantStatus.objects.create(code='ACTIVE', title='Активный')

    def test_create_participant(self):
        """Тестирование успешного создания участника"""
        participant = Participant.objects.create(
            first_name='Иван',
            last_name='Иванов',
            email='ivan.ivanov@example.com',
            phone='+79991234567',
            region='Свердловская область',
            status=self.status,
            category=self.category,
            is_deleted=False
        )
        self.assertEqual(Participant.objects.count(), 1)
        self.assertEqual(participant.email, 'ivan.ivanov@example.com')

    def test_soft_delete_participant(self):
        """Тестирование механизма логического удаления (Soft Delete)"""
        participant = Participant.objects.create(
            first_name='Петр',
            last_name='Петров',
            email='petr@example.com',
            status=self.status,
            category=self.category
        )

        participant.is_deleted = True
        participant.save()

        deleted_count = Participant.objects.filter(is_deleted=True).count()
        self.assertEqual(deleted_count, 1)