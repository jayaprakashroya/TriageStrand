from django.shortcuts import render
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.core.files.storage import default_storage
from django.conf import settings
import hashlib

from apps.core.models import AuditLog
from apps.core.tenancy import get_request_organization
from apps.tickets.models import (
    Ticket, TicketComment, TicketHistory,
    TicketAttachment, TicketWatcher, TicketRelationship,
)
from apps.core.realtime import publish_organization_event
from apps.notifications.models import Notification


class TicketSerializer(serializers.ModelSerializer):
    requester_name = serializers.SerializerMethodField()
    assigned_agent_name = serializers.SerializerMethodField()
    assigned_team_name = serializers.SerializerMethodField()
    human_verified = serializers.SerializerMethodField()
    knowledge_capture_recommended = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = (
            'id', 'display_id', 'title', 'description', 'category', 'priority', 'severity',
            'status', 'requester', 'requester_name', 'assigned_agent', 'assigned_agent_name',
            'assigned_team', 'assigned_team_name', 'sla_deadline', 'first_response_at',
            'resolved_at', 'resolution_notes', 'human_verified', 'knowledge_capture_recommended', 'custom_fields', 'created_at', 'updated_at',
        )
        read_only_fields = ('id', 'organization', 'display_id', 'requester', 'resolved_at', 'created_at', 'updated_at')

    def get_requester_name(self, obj):
        return obj.requester.get_full_name() or obj.requester.username

    def get_assigned_agent_name(self, obj):
        if not obj.assigned_agent:
            return 'Unassigned'
        return obj.assigned_agent.get_full_name() or obj.assigned_agent.username

    def get_assigned_team_name(self, obj):
        return obj.assigned_team.name if obj.assigned_team else 'Unassigned'

    def get_human_verified(self, obj):
        from apps.ai.models import AIRecommendationOutcome
        return AIRecommendationOutcome.objects.filter(
            recommendation__ticket=obj,
            recommendation__organization=obj.organization,
            decision__in=['accepted', 'edited'],
            resolution_verified=True,
        ).exists()

    def get_knowledge_capture_recommended(self, obj):
        from apps.ai.models import TicketAnalysis
        analysis = TicketAnalysis.objects.filter(ticket=obj, organization=obj.organization, analysis_type='rca').order_by('-created_at').first()
        if analysis is None:
            return True
        scores = [item.get('similarity', 0) for item in analysis.evidence if isinstance(item, dict)]
        return not scores or max(scores) < 0.45


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        organization = get_request_organization(self.request)
        if organization is None:
            return Ticket.objects.none()
        queryset = Ticket.objects.select_related('requester', 'assigned_agent', 'assigned_team').filter(
            organization=organization,
            is_deleted=False,
        )
        search = self.request.query_params.get('search')
        status_filter = self.request.query_params.get('status')
        priority = self.request.query_params.get('priority')
        if search:
            queryset = queryset.filter(title__icontains=search) | queryset.filter(description__icontains=search)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if priority:
            queryset = queryset.filter(priority=priority)
        return queryset

    def perform_create(self, serializer):
        organization = get_request_organization(self.request)
        if organization is None:
            raise serializers.ValidationError('A valid organization context is required.')
        count = Ticket.objects.filter(organization=organization).count() + 1
        ticket = serializer.save(
            organization=organization,
            requester=self.request.user,
            display_id=f'SD-{count:05d}',
        )
        TicketHistory.objects.create(ticket=ticket, actor=self.request.user, action='created', new_value={'status': ticket.status})
        from apps.tickets.tasks import generate_ticket_embedding
        try:
            generate_ticket_embedding.delay(str(ticket.id))
        except Exception:
            pass
        AuditLog.objects.create(
            organization=organization,
            actor=self.request.user,
            action='ticket.created',
            object_type='Ticket',
            object_id=str(ticket.id),
        )
        publish_organization_event(
            organization,
            'ticket.created',
            {'id': str(ticket.id), 'display_id': ticket.display_id, 'title': ticket.title, 'requester': ticket.requester.username}
        )
        publish_organization_event(str(organization.id), 'ticket.created', {'ticket_id': str(ticket.id), 'display_id': ticket.display_id, 'title': ticket.title})
        Notification.objects.create(organization=organization, recipient=self.request.user, event_type='ticket.created', title='Incident created', body=f'{ticket.display_id} was created.', payload={'ticket_id': str(ticket.id)})

    def perform_update(self, serializer):
        ticket = serializer.instance
        previous_status = ticket.status
        previous_priority = ticket.priority
        previous_agent = ticket.assigned_agent_id
        requested_status = serializer.validated_data.get('status', previous_status)
        allowed = {'new': {'open','pending','closed'}, 'open': {'in_progress','pending','resolved','closed'}, 'in_progress': {'pending','resolved','open','closed'}, 'pending': {'open','in_progress','resolved','closed'}, 'resolved': {'closed','open'}, 'closed': {'open'}}
        if requested_status != previous_status and requested_status not in allowed.get(previous_status, set()):
            raise serializers.ValidationError({'status': f'Transition from {previous_status} to {requested_status} is not allowed.'})

        before = {'status': previous_status, 'priority': previous_priority, 'assigned_agent': previous_agent}
        ticket = serializer.save()
        after = {'status': ticket.status, 'priority': ticket.priority, 'assigned_agent': ticket.assigned_agent_id}
        if ticket.status == Ticket.Status.RESOLVED and ticket.resolved_at is None:
            ticket.resolved_at = timezone.now()
            ticket.save(update_fields=['resolved_at'])
        if ticket.status == Ticket.Status.RESOLVED:
            from apps.ai.models import AIRecommendationOutcome
            AIRecommendationOutcome.objects.filter(
                recommendation__ticket=ticket,
                recommendation__organization=ticket.organization,
                decision__in=['accepted', 'edited'],
            ).update(resolution_verified=True)
            AuditLog.objects.create(organization=ticket.organization, actor=self.request.user, action='ticket.resolved', object_type='Ticket', object_id=str(ticket.id))
        TicketHistory.objects.create(ticket=ticket, actor=self.request.user, action='updated', previous_value=before, new_value=after)
        publish_organization_event(
            ticket.organization,
            'ticket.updated',
            {'id': str(ticket.id), 'status': ticket.status, 'priority': ticket.priority}
        )
        previous_agent = before.get('agent')
        if previous_agent != ticket.assigned_agent_id and ticket.assigned_agent:
            Notification.objects.create(organization=ticket.organization, recipient=ticket.assigned_agent, event_type='ticket.assigned', title='Ticket assigned', body=f'{ticket.display_id} was assigned to you.', payload={'ticket_id': str(ticket.id)})

    @action(detail=True, methods=['post'])
    def comments(self, request, pk=None):
        ticket = self.get_object()
        body = (request.data.get('body') or '').strip()
        if not body:
            return Response({'detail': 'Comment body is required.'}, status=status.HTTP_400_BAD_REQUEST)
        comment = TicketComment.objects.create(
            ticket=ticket,
            author=request.user,
            body=body,
            is_internal=bool(request.data.get('is_internal', False)),
        )
        if ticket.first_response_at is None and not comment.is_internal:
            ticket.first_response_at = timezone.now()
            ticket.save(update_fields=['first_response_at'])
        publish_organization_event(
            ticket.organization,
            'ticket.comment_added',
            {'ticket_id': str(ticket.id), 'comment_id': str(comment.id), 'body': comment.body, 'is_internal': comment.is_internal}
        )
        recipient = ticket.assigned_agent or ticket.requester
        if recipient and recipient.id != request.user.id:
            Notification.objects.create(organization=ticket.organization, recipient=recipient, event_type='ticket.comment', title='New ticket comment', body=f'New activity on {ticket.display_id}.', payload={'ticket_id': str(ticket.id)})
        return Response({'id': str(comment.id), 'body': comment.body, 'is_internal': comment.is_internal, 'created_at': comment.created_at})

    @action(detail=True, methods=['post'])
    def reopen(self, request, pk=None):
        ticket = self.get_object()
        ticket.status = Ticket.Status.OPEN
        ticket.resolved_at = None
        ticket.save(update_fields=['status', 'resolved_at', 'updated_at'])
        TicketHistory.objects.create(ticket=ticket, actor=request.user, action='reopened', new_value={'status': ticket.status})
        publish_organization_event(
            ticket.organization,
            'ticket.reopened',
            {'id': str(ticket.id), 'status': ticket.status}
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=['post'])
    def upload_attachment(self, request, pk=None):
        ticket = self.get_object()
        uploaded = request.FILES.get('file')
        if uploaded is None:
            return Response({'detail': 'File is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if uploaded.size > settings.MAX_UPLOAD_SIZE:
            return Response({'detail': 'File exceeds the 25 MB upload limit.'}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        if uploaded.content_type not in settings.ALLOWED_UPLOAD_TYPES:
            return Response({'detail': 'Unsupported file type.'}, status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
        key = f"organizations/{ticket.organization_id}/tickets/{ticket.id}/{uploaded.name}"
        saved_name = default_storage.save(key, uploaded)
        uploaded.seek(0)
        content_hash = hashlib.sha256(uploaded.read()).hexdigest()
        attachment = TicketAttachment.objects.create(
            ticket=ticket,
            uploaded_by=request.user,
            file_name=uploaded.name,
            mime_type=uploaded.content_type,
            size=uploaded.size,
            checksum=content_hash,
            s3_key=saved_name,
        )
        TicketHistory.objects.create(ticket=ticket, actor=request.user, action='attachment_added', new_value={'attachment_id': str(attachment.id), 'file_name': attachment.file_name})
        publish_organization_event(
            ticket.organization,
            'ticket.attachment_added',
            {'ticket_id': str(ticket.id), 'attachment_id': str(attachment.id), 'file_name': attachment.file_name}
        )
        return Response({'id': str(attachment.id), 'file_name': attachment.file_name, 'mime_type': attachment.mime_type, 'size': attachment.size}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def bulk(self, request):
        ticket_ids = request.data.get('ticket_ids') or []
        action_name = request.data.get('action')
        tickets = self.get_queryset().filter(id__in=ticket_ids)
        if action_name == 'close':
            tickets.update(status=Ticket.Status.CLOSED)
        elif action_name == 'resolve':
            tickets.update(status=Ticket.Status.RESOLVED, resolved_at=timezone.now())
        elif action_name == 'reopen':
            tickets.update(status=Ticket.Status.OPEN, resolved_at=None)
        else:
            return Response({'detail': 'Unsupported bulk action.'}, status=status.HTTP_400_BAD_REQUEST)
        for ticket in tickets:
            TicketHistory.objects.create(ticket=ticket, actor=request.user, action=f'bulk_{action_name}', new_value={'status': ticket.status})
            publish_organization_event(
                ticket.organization,
                f'ticket.bulk_{action_name}',
                {'ticket_id': str(ticket.id), 'status': ticket.status}
            )
        return Response({'updated': tickets.count()})

    @action(detail=True, methods=['post'])
    def escalate(self, request, pk=None):
        ticket = self.get_object()
        ticket.priority = Ticket.Priority.URGENT
        ticket.save(update_fields=['priority', 'updated_at'])
        TicketHistory.objects.create(ticket=ticket, actor=request.user, action='escalated', previous_value={'priority': 'previous'}, new_value={'priority': 'urgent', 'reason': request.data.get('reason', '')})
        publish_organization_event(
            ticket.organization,
            'ticket.escalated',
            {'id': str(ticket.id), 'priority': 'urgent'}
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=['post'])
    def watch(self, request, pk=None):
        ticket = self.get_object()
        watcher, created = TicketWatcher.objects.get_or_create(ticket=ticket, user=request.user)
        if not created:
            watcher.delete()
            return Response({'watching': False})
        return Response({'watching': True})

    @action(detail=True, methods=['post'])
    def link(self, request, pk=None):
        ticket = self.get_object()
        organization = ticket.organization
        child = Ticket.objects.filter(id=request.data.get('child_id'), organization=organization).first()
        if child is None:
            return Response({'detail': 'Related ticket not found.'}, status=status.HTTP_404_NOT_FOUND)
        relation, _ = TicketRelationship.objects.get_or_create(parent=ticket, child=child, relationship_type=request.data.get('relationship_type', 'related'))
        return Response({'parent': str(relation.parent_id), 'child': str(relation.child_id), 'relationship_type': relation.relationship_type})

    @action(detail=False, methods=['post'])
    def duplicates(self, request):
        organization = get_request_organization(request)
        title = (request.data.get('title') or '').strip().lower()
        description = (request.data.get('description') or '').strip().lower()
        if organization is None:
            return Response({'detail': 'A valid organization context is required.'}, status=status.HTTP_400_BAD_REQUEST)
        text = f'{title}\n{description}'.strip()
        if not text:
            return Response({'detail': 'Title or description is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            from apps.knowledge.services import MiniLMEmbeddingService
            query_embedding = MiniLMEmbeddingService.embed_text(text)
        except Exception:
            query_embedding = None
        matches = []
        similarity_method = 'embedding'
        if query_embedding is not None:
            from apps.knowledge.views import cosine_similarity
            candidates = Ticket.objects.filter(organization=organization, is_deleted=False, ai_embedding__isnull=False).exclude(status__in=[Ticket.Status.RESOLVED, Ticket.Status.CLOSED])[:500]
            for ticket in candidates:
                score = cosine_similarity(query_embedding, list(ticket.ai_embedding or []))
                if score >= 0.35:
                    matches.append({'ticket_id': str(ticket.id), 'display_id': ticket.display_id, 'title': ticket.title, 'status': ticket.status, 'similarity': round(score, 3), 'similarity_method': similarity_method})
        else:
            similarity_method = 'lexical_fallback'
            words = set(text.split())
            for ticket in Ticket.objects.filter(organization=organization, is_deleted=False).exclude(status__in=[Ticket.Status.RESOLVED, Ticket.Status.CLOSED])[:200]:
                candidate_words = set((ticket.title + ' ' + ticket.description).lower().split())
                union = words | candidate_words
                score = len(words & candidate_words) / len(union) if union else 0
                if score >= 0.25:
                    matches.append({'ticket_id': str(ticket.id), 'display_id': ticket.display_id, 'title': ticket.title, 'status': ticket.status, 'similarity': round(score, 3), 'similarity_method': similarity_method})
        matches.sort(key=lambda item: item['similarity'], reverse=True)
        return Response(matches[:10])

    @action(detail=True, methods=['get'])
    def attachments(self, request, pk=None):
        ticket = self.get_object()
        return Response([{
            'id': str(item.id), 'file_name': item.file_name, 'mime_type': item.mime_type,
            'size': item.size, 'checksum': item.checksum, 'created_at': item.created_at,
        } for item in ticket.attachments.all()])

    @action(detail=True, methods=['get'], url_path='attachments/(?P<attachment_id>[^/.]+)/download')
    def download_attachment(self, request, pk=None, attachment_id=None):
        ticket = self.get_object()
        attachment = ticket.attachments.filter(id=attachment_id).first()
        if attachment is None:
            return Response({'detail': 'Attachment not found.'}, status=status.HTTP_404_NOT_FOUND)
        file_object = default_storage.open(attachment.s3_key, 'rb')
        from django.http import FileResponse
        return FileResponse(file_object, as_attachment=True, filename=attachment.file_name)

    @action(detail=True, methods=['post'])
    def presign_attachment(self, request, pk=None):
        ticket = self.get_object()
        file_name = (request.data.get('file_name') or '').strip()
        content_type = (request.data.get('content_type') or 'application/octet-stream').strip()
        if not file_name:
            return Response({'detail': 'File name is required.'}, status=status.HTTP_400_BAD_REQUEST)
        key = f"organizations/{ticket.organization_id}/tickets/{ticket.id}/{file_name}"
        if settings.AWS_STORAGE_BUCKET_NAME:
            import boto3
            client_kwargs = {'region_name': settings.AWS_S3_REGION_NAME}
            if getattr(settings, 'AWS_S3_ENDPOINT_URL', ''):
                client_kwargs['endpoint_url'] = settings.AWS_S3_ENDPOINT_URL
            client = boto3.client('s3', **client_kwargs)
            url = client.generate_presigned_url('put_object', Params={'Bucket': settings.AWS_STORAGE_BUCKET_NAME, 'Key': key, 'ContentType': content_type}, ExpiresIn=900)
            return Response({'upload_url': url, 'key': key, 'expires_in': 900})
        return Response({'upload_url': None, 'key': key, 'expires_in': 0, 'detail': 'S3 is not configured; use direct multipart upload.'})

    @action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        ticket = self.get_object()
        comments = []
        for item in TicketComment.objects.filter(ticket=ticket).select_related('author').order_by('created_at'):
            comments.append({
                'id': str(item.id),
                'type': 'internal_note' if item.is_internal else 'public_reply',
                'author': item.author.get_full_name() or item.author.username,
                'body': item.body,
                'is_internal': item.is_internal,
                'created_at': item.created_at,
            })
        history = []
        for item in TicketHistory.objects.filter(ticket=ticket).select_related('actor').order_by('created_at'):
            history.append({
                'id': str(item.id),
                'actor': item.actor.get_full_name() or item.actor.username if item.actor else 'System',
                'action': item.action,
                'previous_value': item.previous_value,
                'new_value': item.new_value,
                'created_at': item.created_at,
            })
        return Response({'comments': comments, 'history': history})
