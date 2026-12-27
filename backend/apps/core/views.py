from django.shortcuts import render
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import CSATResponse
from apps.core.tenancy import get_request_organization
from apps.tickets.models import Ticket


def _database_health_status():
    from django.db import connection

    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        return 'ok'
    except Exception:
        return 'error'


class CSATView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        organization = get_request_organization(request)
        ticket_id = request.data.get('ticket_id')
        ticket = Ticket.objects.filter(organization=organization).filter(display_id=ticket_id).first()
        if ticket is None:
            try:
                ticket = Ticket.objects.filter(id=ticket_id, organization=organization).first()
            except (TypeError, ValueError):
                ticket = None
        if ticket is None:
            return Response({'detail': 'Ticket not found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            score = int(request.data.get('score', 0))
        except (TypeError, ValueError):
            score = 0
        if score < 1 or score > 5:
            return Response({'detail': 'CSAT score must be between 1 and 5.'}, status=status.HTTP_400_BAD_REQUEST)
        response = CSATResponse.objects.update_or_create(
            organization=organization,
            ticket=ticket,
            requester=request.user,
            defaults={'score': score, 'feedback': request.data.get('feedback', '')},
        )[0]
        return Response({'id': str(response.id), 'score': response.score, 'created_at': response.created_at}, status=status.HTTP_201_CREATED)


class HealthView(APIView):
    permission_classes = []

    def get(self, request):
        database = _database_health_status()
        response_status = status.HTTP_200_OK if database == 'ok' else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(
            {'status': 'ok' if database == 'ok' else 'degraded', 'database': database, 'timestamp': timezone.now()},
            status=response_status,
        )

# Create your views here.
