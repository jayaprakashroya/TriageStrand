from django.shortcuts import render
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.tickets.models import Ticket
from apps.knowledge.models import KnowledgeArticle
from apps.core.tenancy import get_request_organization
from apps.ai.models import AIRecommendation, AIRecommendationOutcome


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response({'detail': 'A valid organization context is required.'}, status=400)

        tickets = Ticket.objects.filter(organization=organization, is_deleted=False)
        open_statuses = ['new', 'open', 'in_progress', 'pending']
        resolved_tickets = tickets.filter(status='resolved', resolved_at__isnull=False)
        resolution_seconds = []
        for ticket in resolved_tickets:
            duration = (ticket.resolved_at - ticket.created_at).total_seconds()
            if duration >= 0:
                resolution_seconds.append(duration)
        average_resolution = sum(resolution_seconds) / len(resolution_seconds) if resolution_seconds else 0

        response_seconds = []
        for ticket in tickets.filter(first_response_at__isnull=False):
            duration = (ticket.first_response_at - ticket.created_at).total_seconds()
            if duration >= 0:
                response_seconds.append(duration)
        average_response = sum(response_seconds) / len(response_seconds) if response_seconds else 0

        from apps.tenants.models import Membership
        membership = Membership.objects.select_related('role').filter(
            organization=organization,
            user=request.user,
            is_active=True,
        ).first()
        role_name = membership.role.name if membership else 'Unknown'

        super_admin_metrics = {}
        if request.user.is_superuser:
            from django.contrib.auth.models import User
            from apps.tenants.models import Organization
            super_admin_metrics = {
                'total_organizations': Organization.objects.filter(is_deleted=False).count(),
                'active_users': User.objects.filter(is_active=True).count(),
            }

        recommendations = AIRecommendation.objects.filter(organization=organization)
        outcomes = AIRecommendationOutcome.objects.filter(recommendation__organization=organization)
        accepted = outcomes.filter(decision='accepted').count()
        rejected = outcomes.filter(decision='rejected').count()
        edited = outcomes.filter(decision='edited').count()
        total_outcomes = outcomes.count()

        return Response({
            'role': role_name,
            'total_incidents': tickets.count(),
            'open_incidents': tickets.filter(status__in=open_statuses).count(),
            'resolved_incidents': resolved_tickets.count(),
            'high_priority_incidents': tickets.filter(priority__in=['high', 'urgent']).count(),
            'average_resolution_seconds': round(average_resolution),
            'average_first_response_seconds': round(average_response),
            'published_articles': KnowledgeArticle.objects.filter(organization=organization, is_published=True).count(),
            'generated_at': timezone.now(),
            'total_recommendations': recommendations.count(),
            'accepted_recommendations': accepted,
            'rejected_recommendations': rejected,
            'edited_recommendations': edited,
            'total_outcomes': total_outcomes,
            'ai_recommendations': recommendations.count(),
            'ai_accepted': accepted,
            'ai_rejected': rejected,
            'ai_edited': edited,
            'ai_acceptance_rate': round((accepted / total_outcomes * 100) if total_outcomes else 0, 2),
            **super_admin_metrics,
        })

# Create your views here.
