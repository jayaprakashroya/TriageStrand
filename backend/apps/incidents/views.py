from django.shortcuts import render
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.incidents.models import IncidentCluster, MajorIncident
from apps.core.tenancy import get_request_organization
from apps.core.models import AuditLog


class IncidentClusterView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response([])
        clusters = IncidentCluster.objects.filter(organization=organization).order_by('-detected_at')[:50]
        return Response([{
            'id': str(item.id),
            'title': item.title,
            'category': item.category,
            'ticket_count': item.ticket_count,
            'risk_level': item.risk_level,
            'status': item.status,
            'affected_services': item.affected_services,
        } for item in clusters])

    def post(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response({'detail': 'A valid organization context is required.'}, status=status.HTTP_400_BAD_REQUEST)
        category = (request.data.get('category') or 'General').strip()
        tickets = list(__import__('apps.tickets.models', fromlist=['Ticket']).Ticket.objects.filter(organization=organization, is_deleted=False, category__iexact=category)[:500])
        if not tickets:
            return Response({'created': 0, 'clusters': []})
        cluster, _ = IncidentCluster.objects.update_or_create(
            organization=organization,
            title=f'Recurring {category} incidents',
            defaults={'category': category, 'ticket_count': len(tickets), 'risk_level': 'high' if len(tickets) >= 10 else 'medium', 'status': 'active'},
        )
        cluster.tickets.set(tickets)
        return Response({'created': 1, 'clusters': [{'id': str(cluster.id), 'title': cluster.title, 'ticket_count': cluster.ticket_count, 'risk_level': cluster.risk_level}]})


class MajorIncidentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response([])
        incidents = MajorIncident.objects.filter(organization=organization).order_by('-created_at')[:50]
        return Response([{
            'id': str(item.id), 'title': item.title, 'status': item.status,
            'summary': item.summary, 'post_mortem': item.post_mortem,
            'cluster_id': str(item.cluster_id) if item.cluster_id else None,
            'cluster_title': item.cluster.title if item.cluster_id else None,
            'ticket_count': item.cluster.ticket_count if item.cluster_id else 0,
        } for item in incidents])

    def post(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response({'detail': 'A valid organization context is required.'}, status=status.HTTP_400_BAD_REQUEST)
        title = (request.data.get('title') or '').strip()
        cluster_id = request.data.get('cluster_id')
        cluster = IncidentCluster.objects.filter(id=cluster_id, organization=organization).first() if cluster_id else None
        if cluster_id and cluster is None:
            return Response({'detail': 'Cluster not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not title and cluster:
            title = cluster.title
        if not title:
            return Response({'detail': 'Title is required.'}, status=status.HTTP_400_BAD_REQUEST)
        incident = MajorIncident.objects.create(
            organization=organization,
            cluster=cluster,
            title=title,
            summary=request.data.get('summary') or (f'Early-warning cluster containing {cluster.ticket_count} semantically similar tickets.' if cluster else ''),
            status='proposed',
        )
        AuditLog.objects.create(organization=organization, actor=request.user, action='major_incident.proposed', object_type='MajorIncident', object_id=str(incident.id))
        return Response({'id': str(incident.id), 'title': incident.title, 'status': incident.status, 'cluster_id': str(cluster.id) if cluster else None}, status=status.HTTP_201_CREATED)

    def patch(self, request):
        organization = get_request_organization(request)
        incident_id = request.data.get('incident_id')
        incident = None
        try:
            incident = MajorIncident.objects.filter(id=incident_id, organization=organization).first()
        except (TypeError, ValueError):
            incident = None
        if incident is None:
            incident = MajorIncident.objects.filter(title=incident_id, organization=organization).first()
        if incident is None:
            return Response({'detail': 'Major incident not found.'}, status=status.HTTP_404_NOT_FOUND)
        if request.data.get('approve'):
            broadcast_message = (request.data.get('broadcast_message') or '').strip()
            if incident.cluster_id and not broadcast_message:
                return Response({'detail': 'A human-reviewed broadcast message is required to approve this cluster incident.'}, status=status.HTTP_400_BAD_REQUEST)
            incident.status = 'approved'
            incident.approved_by = request.user
            incident.save(update_fields=['status', 'approved_by', 'updated_at'])
            AuditLog.objects.create(organization=organization, actor=request.user, action='major_incident.approved', object_type='MajorIncident', object_id=str(incident.id))
            if incident.cluster_id and broadcast_message:
                from apps.tickets.models import TicketComment
                from apps.notifications.models import Notification
                from apps.core.realtime import publish_organization_event
                affected_tickets = incident.cluster.tickets.filter(organization=organization, is_deleted=False).select_related('requester')
                recipient_ids = set()
                for ticket in affected_tickets:
                    TicketComment.objects.create(ticket=ticket, author=request.user, body=broadcast_message, is_internal=False)
                    recipient_ids.add(ticket.requester_id)
                for recipient_id in recipient_ids:
                    Notification.objects.create(
                        organization=organization,
                        recipient_id=recipient_id,
                        event_type='major_incident.broadcast',
                        title=f'Update: {incident.title}',
                        body=broadcast_message[:500],
                        payload={'major_incident_id': str(incident.id), 'cluster_id': str(incident.cluster_id)},
                    )
                publish_organization_event(organization, 'major_incident.broadcast', {
                    'major_incident_id': str(incident.id),
                    'cluster_id': str(incident.cluster_id),
                    'ticket_count': len(recipient_ids),
                    'title': incident.title,
                })
        if 'post_mortem' in request.data:
            incident.post_mortem = request.data['post_mortem']
            incident.save(update_fields=['post_mortem', 'updated_at'])
        if request.data.get('generate_post_mortem'):
            from django.conf import settings
            import json
            if not getattr(settings, 'GEMINI_API_KEY', ''):
                return Response({'detail': 'GEMINI_API_KEY is not configured.'}, status=503)
            try:
                from google import genai
                client = genai.Client(api_key=settings.GEMINI_API_KEY)
                prompt = f'''Return valid JSON with incident_summary, business_impact, timeline, root_cause_hypotheses, confirmed_cause, detection_method, resolution_steps, contributing_factors, preventive_actions, responsible_teams, lessons_learned. Major incident: {incident.title}. {incident.summary}.'''
                response = client.models.generate_content(model=settings.GEMINI_MODEL, contents=prompt)
                incident.post_mortem = json.loads(response.text)
                incident.save(update_fields=['post_mortem', 'updated_at'])
            except Exception as exc:
                return Response({'detail': 'Post-mortem generation failed.', 'error': str(exc)}, status=502)
        return Response({'id': str(incident.id), 'status': incident.status, 'post_mortem': incident.post_mortem})
