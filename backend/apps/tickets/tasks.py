from celery import shared_task


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def generate_ticket_embedding(self, ticket_id):
    from apps.tickets.models import Ticket
    from apps.knowledge.services import MiniLMEmbeddingService

    ticket = Ticket.objects.filter(id=ticket_id).first()
    if ticket is None:
        return {'status': 'missing'}
    embedding = MiniLMEmbeddingService.embed_text(f'{ticket.title}\n{ticket.description}\n{ticket.category}')
    ticket.ai_embedding = embedding
    ticket.embedding_model = MiniLMEmbeddingService.model_name
    ticket.save(update_fields=['ai_embedding', 'embedding_model', 'updated_at'])
    warning = detect_early_cluster(ticket)
    return {'status': 'completed', 'dimensions': len(embedding), 'early_warning': warning}


def detect_early_cluster(ticket):
    """Publish an early warning before a full recurring-incident cluster threshold."""
    from datetime import timedelta
    from django.utils import timezone
    from apps.core.realtime import publish_organization_event
    from apps.incidents.models import IncidentCluster
    from apps.knowledge.views import cosine_similarity
    from apps.tickets.models import Ticket

    if not ticket.ai_embedding or ticket.is_deleted:
        return None
    cutoff = timezone.now() - timedelta(minutes=30)
    recent = Ticket.objects.filter(
        organization=ticket.organization,
        is_deleted=False,
        created_at__gte=cutoff,
        ai_embedding__isnull=False,
    ).exclude(id=ticket.id).order_by('-created_at')[:250]
    matches = [(candidate, cosine_similarity(list(ticket.ai_embedding), list(candidate.ai_embedding or []))) for candidate in recent]
    matches = [(candidate, score) for candidate, score in matches if score >= 0.82]
    if len(matches) < 2:
        return None

    related = [ticket] + [candidate for candidate, _ in matches]
    average_similarity = sum([score for _, score in matches]) / len(matches)
    cluster_title = f'Pattern emerging: {ticket.category or "General"} incidents'
    cluster, created = IncidentCluster.objects.get_or_create(
        organization=ticket.organization,
        title=cluster_title,
        defaults={
            'category': ticket.category,
            'ticket_count': len(related),
            'risk_level': 'high' if len(related) >= 5 else 'medium',
            'status': 'active',
        },
    )
    previous_count = cluster.ticket_count
    cluster.ticket_count = max(previous_count, len(related))
    cluster.risk_level = 'high' if cluster.ticket_count >= 5 else 'medium'
    cluster.status = 'active'
    cluster.save(update_fields=['ticket_count', 'risk_level', 'status', 'updated_at'])
    cluster.tickets.add(*related)
    if created or cluster.ticket_count > previous_count:
        publish_organization_event(ticket.organization, 'cluster.detected', {
            'cluster_id': str(cluster.id),
            'title': cluster.title,
            'category': cluster.category,
            'ticket_count': cluster.ticket_count,
            'similarity': round(average_similarity, 3),
            'ticket_ids': [str(item.id) for item in related],
            'window_minutes': 30,
        })
    return {'cluster_id': str(cluster.id), 'ticket_count': cluster.ticket_count, 'similarity': round(average_similarity, 3)}
