import django_filters
from .models import Participant

class ParticipantFilter(django_filters.FilterSet):
    created_at__gte = django_filters.DateFilter(
        field_name='created_at',
        lookup_expr='gte',
        label='Дата регистрации от'
    )
    created_at__lte = django_filters.DateFilter(
        field_name='created_at',
        lookup_expr='lte',
        label='Дата регистрации до'
    )

    class Meta:
        model = Participant
        fields = ["region", "status__code", "category__name"]