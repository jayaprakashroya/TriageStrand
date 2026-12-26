import hashlib
import json
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core import signing
from django.core.serializers.json import DjangoJSONEncoder
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts.models import EmailVerification, Invitation
from apps.ai.models import TicketAnalysis
from apps.core.models import AuditLog, CSATResponse
from apps.incidents.models import IncidentCluster, MajorIncident
from apps.knowledge.models import KnowledgeArticle, KnowledgeDocument
from apps.tenants.models import Membership, Organization, Role
from apps.tickets.models import Ticket, TicketAttachment, TicketComment, TicketHistory

SESSION_ORGANIZATION_KEY = 'ui_organization_id'
OPEN_STATUSES = ('new', 'open', 'in_progress', 'pending')
ALLOWED_STATUS_TRANSITIONS = {
    'new': {'open', 'pending', 'closed'},
    'open': {'in_progress', 'pending', 'resolved', 'closed'},
    'in_progress': {'pending', 'resolved', 'open', 'closed'},
    'pending': {'open', 'in_progress', 'resolved', 'closed'},
    'resolved': {'closed', 'open'},
    'closed': {'open'},
}


def _memberships_for(user):
    return Membership.objects.select_related('organization', 'role').filter(
        user=user,
        is_active=True,
        organization__is_deleted=False,
    ).order_by('organization__name')


def _selected_membership(request):
    organization_id = request.session.get(SESSION_ORGANIZATION_KEY)
    if not organization_id or not request.user.is_authenticated:
        return None
    return _memberships_for(request.user).filter(organization_id=organization_id).first()


def _require_membership(request):
    membership = _selected_membership(request)
    if membership is None:
        return None
    return membership


def _ui_context(request, membership=None, **extra):
    return {
        'selected_membership': membership or _selected_membership(request),
        'current_memberships': _memberships_for(request.user) if request.user.is_authenticated else (),
        'unread_notifications': (
            membership.organization.notifications.filter(recipient=request.user, is_read=False).count()
            if membership and request.user.is_authenticated else 0
        ),
        'recent_notifications': (
            membership.organization.notifications.filter(recipient=request.user).order_by('-created_at')[:5]
            if membership and request.user.is_authenticated else ()
        ),
        **extra,
    }


def _workspace_admin(membership):
    if membership is None:
        return False
    role_name = membership.role.name.casefold()
    permissions = membership.role.permissions or {}
    return (
        any(word in role_name for word in ('admin', 'owner'))
        or bool(permissions.get('manage_users') or permissions.get('manage_organization'))
    )


def _is_requester(membership):
    role_name = membership.role.name.casefold()
    return 'requester' in role_name or 'end user' in role_name


def _can_manage_tickets(membership):
    if membership is None:
        return False
    role_name = membership.role.name.casefold()
    permissions = membership.role.permissions or {}
    return (
        any(word in role_name for word in ('admin', 'owner', 'agent', 'support'))
        or bool(permissions.get('manage_tickets') or permissions.get('triage_tickets'))
    )


def _ticket_queryset(organization):
    return Ticket.objects.filter(organization=organization, is_deleted=False).select_related(
        'requester', 'assigned_agent', 'assigned_team'
    )


def _ticket_activity_trend(tickets, days):
    today = timezone.localdate()
    start_date = today - timedelta(days=days - 1)
    counts = {
        item['day']: item['count']
        for item in tickets.filter(created_at__date__gte=start_date).annotate(
            day=TruncDate('created_at', tzinfo=timezone.get_current_timezone())
        ).values('day').annotate(count=Count('id'))
    }
    maximum = max(counts.values(), default=0)
    return [
        {
            'date': start_date + timedelta(days=index),
            'label': (start_date + timedelta(days=index)).strftime('%b %d').replace(' 0', ' '),
            'count': counts.get(start_date + timedelta(days=index), 0),
            'height': max(7, round(counts.get(start_date + timedelta(days=index), 0) * 100 / maximum)) if maximum else 7,
        }
        for index in range(days)
    ]


def workspace_home(request):
    if request.user.is_authenticated:
        if _selected_membership(request):
            return redirect('core_ui:dashboard')
        return redirect('core_ui:organization-select')
    return redirect('core_ui:landing')


def landing_page(request):
    if request.user.is_authenticated:
        return redirect('core_ui:home')
    return render(request, 'core_ui/landing.html')


@require_http_methods(['GET', 'POST'])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('core_ui:home')

    error = ''
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        if '@' in username:
            user_record = get_user_model().objects.filter(email__iexact=username).first()
            username = user_record.get_username() if user_record else username
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            memberships = _memberships_for(user)
            if memberships.count() == 1:
                request.session[SESSION_ORGANIZATION_KEY] = str(memberships.first().organization_id)
                return redirect('core_ui:dashboard')
            return redirect('core_ui:organization-select')
        error = 'The username or password was not recognized.'

    return render(request, 'core_ui/login.html', {'error': error})


@require_http_methods(['GET', 'POST'])
def register_view(request):
    if request.user.is_authenticated:
        return redirect('core_ui:home')
    error = ''
    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()
        email = (request.POST.get('email') or '').strip().lower()
        organization_name = (request.POST.get('organization_name') or '').strip()
        password = request.POST.get('password') or ''
        User = get_user_model()
        if not name or not email or not organization_name:
            error = 'Name, email, and organization are required.'
        elif User.objects.filter(Q(username__iexact=email) | Q(email__iexact=email)).exists():
            error = 'An account with that email already exists.'
        else:
            user = User(username=email, email=email, first_name=name)
            try:
                validate_password(password, user)
            except ValidationError as exc:
                error = ' '.join(exc.messages)
            if not error:
                with transaction.atomic():
                    user = User.objects.create_user(username=email, email=email, password=password, first_name=name)
                    base_slug = slugify(organization_name) or 'organization'
                    slug = base_slug
                    suffix = 1
                    while Organization.objects.filter(slug=slug).exists():
                        slug = f'{base_slug}-{suffix}'
                        suffix += 1
                    organization = Organization.objects.create(name=organization_name, slug=slug)
                    role, _created = Role.objects.get_or_create(name='Tenant Admin')
                    Membership.objects.create(organization=organization, user=user, role=role)
                    try:
                        from apps.core.demo_data import seed_tenant_demo_data

                        seed_tenant_demo_data(organization, user)
                    except Exception:
                        pass
                login(request, user)
                request.session[SESSION_ORGANIZATION_KEY] = str(organization.id)
                return redirect('core_ui:dashboard')
    return render(request, 'core_ui/register.html', {'error': error})


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def organization_select(request):
    memberships = _memberships_for(request.user)
    if request.method == 'POST':
        membership = memberships.filter(organization_id=request.POST.get('organization_id', '')).first()
        if membership is None:
            messages.error(request, 'Select an organization you belong to.')
        else:
            request.session[SESSION_ORGANIZATION_KEY] = str(membership.organization_id)
            return redirect('core_ui:dashboard')

    return render(request, 'core_ui/organization_select.html', _ui_context(
        request,
        memberships=memberships,
    ))


@login_required(login_url='/app/login/')
@require_POST
def logout_view(request):
    logout(request)
    return redirect('core_ui:landing')


@login_required(login_url='/app/login/')
def dashboard(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')

    tickets = _ticket_queryset(membership.organization)
    if _is_requester(membership):
        tickets = tickets.filter(requester=request.user)
    total = tickets.count()
    open_count = tickets.filter(status__in=OPEN_STATUSES).count()
    resolved_count = tickets.filter(status__in=('resolved', 'closed')).count()
    priority_count = tickets.filter(priority__in=('high', 'urgent'), status__in=OPEN_STATUSES).count()
    responded = [
        max(0, round((ticket.first_response_at - ticket.created_at).total_seconds()))
        for ticket in tickets.filter(first_response_at__isnull=False)
    ]
    resolved_durations = [
        max(0, round((ticket.resolved_at - ticket.created_at).total_seconds()))
        for ticket in tickets.filter(resolved_at__isnull=False)
    ]
    recent = tickets.order_by('-updated_at')[:8]
    category_counts = tickets.values('category').annotate(count=Count('id')).order_by('-count')[:6]
    clusters = IncidentCluster.objects.filter(organization=membership.organization).order_by('-detected_at')[:5]
    csat_summary = CSATResponse.objects.filter(organization=membership.organization).aggregate(
        average=Avg('score'), count=Count('id')
    )
    today = timezone.localdate()
    resolved_today = tickets.filter(resolved_at__date=today).count()
    range_value = request.GET.get('range', '30')
    range_days = int(range_value) if range_value in {'7', '30', '90'} else 30
    return render(request, 'core_ui/dashboard.html', _ui_context(
        request,
        membership,
        total=total,
        open_count=open_count,
        resolved_count=resolved_count,
        priority_count=priority_count,
        average_first_response=round(sum(responded) / len(responded)) if responded else None,
        average_resolution=round(sum(resolved_durations) / len(resolved_durations)) if resolved_durations else None,
        resolved_today=resolved_today,
        range_days=range_days,
        activity_trend=_ticket_activity_trend(tickets, range_days),
        recent_tickets=recent,
        category_counts=category_counts,
        clusters=clusters,
        csat_average=round(csat_summary['average'], 1) if csat_summary['average'] is not None else None,
        csat_count=csat_summary['count'],
        unread_notifications=membership.organization.notifications.filter(recipient=request.user, is_read=False).count(),
    ))


@login_required(login_url='/app/login/')
def ticket_list(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')

    tickets = _ticket_queryset(membership.organization)
    if _is_requester(membership):
        tickets = tickets.filter(requester=request.user)
    search = (request.GET.get('q') or '').strip()
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    valid_statuses = {value for value, _label in Ticket.Status.choices}
    valid_priorities = {value for value, _label in Ticket.Priority.choices}
    if search:
        tickets = tickets.filter(
            Q(display_id__icontains=search) | Q(title__icontains=search) | Q(description__icontains=search)
        )
    if status_filter in valid_statuses:
        tickets = tickets.filter(status=status_filter)
    else:
        status_filter = ''
    if priority_filter in valid_priorities:
        tickets = tickets.filter(priority=priority_filter)
    else:
        priority_filter = ''

    view_mode = request.GET.get('view') == 'board'
    if view_mode:
        board_tickets = list(tickets.order_by('-updated_at')[:300])
        board_columns = [
            {
                'value': value,
                'label': label,
                'tickets': [ticket for ticket in board_tickets if ticket.status == value],
            }
            for value, label in Ticket.Status.choices
        ]
        page = None
    else:
        page = Paginator(tickets.order_by('-created_at'), 20).get_page(request.GET.get('page'))
        board_columns = []
    return render(request, 'core_ui/ticket_list.html', _ui_context(
        request,
        membership,
        page=page,
        search=search,
        status_filter=status_filter,
        priority_filter=priority_filter,
        view_mode=view_mode,
        board_columns=board_columns,
        status_choices=Ticket.Status.choices,
        priority_choices=Ticket.Priority.choices,
    ))


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def ticket_create(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    if request.method == 'POST':
        title = (request.POST.get('title') or '').strip()
        description = (request.POST.get('description') or '').strip()
        priority = request.POST.get('priority', Ticket.Priority.MEDIUM)
        category = (request.POST.get('category') or 'General').strip()
        if not title or not description or priority not in Ticket.Priority.values:
            messages.error(request, 'Provide a title, description, and valid priority.')
        else:
            with transaction.atomic():
                organization = membership.organization
                count = Ticket.objects.select_for_update().filter(organization=organization).count() + 1
                ticket = Ticket.objects.create(
                    organization=organization,
                    display_id=f'SD-{count:05d}',
                    title=title,
                    description=description,
                    category=category,
                    priority=priority,
                    severity='critical' if priority == Ticket.Priority.URGENT else priority,
                    status=Ticket.Status.OPEN,
                    requester=request.user,
                )
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action='created',
                    new_value={'status': ticket.status},
                )
                AuditLog.objects.create(
                    organization=organization,
                    actor=request.user,
                    action='ticket.created',
                    object_type='Ticket',
                    object_id=str(ticket.id),
                )
                try:
                    from apps.tickets.tasks import generate_ticket_embedding

                    generate_ticket_embedding.delay(str(ticket.id))
                except Exception:
                    pass
            messages.success(request, f'{ticket.display_id} was created.')
            return redirect('core_ui:ticket-detail', ticket_id=ticket.id)

    return render(request, 'core_ui/ticket_create.html', _ui_context(request, membership))


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def ticket_detail(request, ticket_id):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    tickets = _ticket_queryset(membership.organization)
    if _is_requester(membership):
        tickets = tickets.filter(requester=request.user)
    ticket = get_object_or_404(tickets, pk=ticket_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        ai_actions = {
            'ai_rca': ('apps.ai.views', 'AnalyzeTicketView', 'post', {'ticket_id': str(ticket.id)}),
            'ai_reply': ('apps.ai.views', 'ReplyGeneratorView', 'post', {'ticket_id': str(ticket.id), 'tone': request.POST.get('tone', 'professional')}),
            'ai_routing': ('apps.ai.views', 'RoutingRecommendationView', 'post', {'ticket_id': str(ticket.id)}),
            'ai_sentiment': ('apps.ai.views', 'SentimentAnalysisView', 'post', {'text': f'{ticket.title}\n{ticket.description}'}),
            'ai_resolution': ('apps.ai.views', 'ResolutionConfidenceView', 'post', {'ticket_id': str(ticket.id), 'resolution': request.POST.get('resolution', ticket.resolution_notes)}),
        }
        if action in ai_actions:
            module_name, view_name, method, data = ai_actions[action]
            view_class = getattr(__import__(module_name, fromlist=[view_name]), view_name)
            response = _call_tenant_ai_view(view_class, request, data, method=method)
            result_key = f'ui_ticket_ai_{ticket.id}'
            if response.status_code >= 400:
                request.session[result_key] = {'error': response.data.get('detail', 'AI assistance is currently unavailable.')}
                messages.error(request, response.data.get('detail', 'AI assistance is currently unavailable.'))
            else:
                safe_data = json.loads(json.dumps(response.data, cls=DjangoJSONEncoder))
                request.session[result_key] = {'action': action, 'data': safe_data}
                messages.success(request, 'AI guidance is ready. Review it before applying any recommendation.')
            return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
        elif action == 'ai_decision':
            from apps.ai.views import RecommendationOutcomeView

            result_key = f'ui_ticket_ai_{ticket.id}'
            current_result = request.session.get(result_key, {})
            recommendation_id = (current_result.get('data') or {}).get('recommendation_id')
            if not recommendation_id:
                messages.error(request, 'There is no AI recommendation available to record.')
            else:
                response = _call_tenant_ai_view(
                    RecommendationOutcomeView,
                    request,
                    {
                        'decision': request.POST.get('decision'),
                        'edited_payload': {'draft_reply': (request.POST.get('draft_reply') or '').strip()},
                    },
                    recommendation_id=recommendation_id,
                )
                if response.status_code >= 400:
                    messages.error(request, response.data.get('detail', 'Unable to record this recommendation decision.'))
                else:
                    current_result['decision'] = response.data.get('status')
                    request.session[result_key] = current_result
                    messages.success(request, 'Your review decision was recorded. It did not send a reply or change ticket assignment.')
            return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
        elif action == 'ai_similar':
            from apps.ai.views import SimilarTicketsView

            response = _call_tenant_ai_view(SimilarTicketsView, request, {}, method='get', ticket_id=str(ticket.id))
            request.session[f'ui_ticket_ai_{ticket.id}'] = (
                {'action': action, 'data': json.loads(json.dumps(response.data, cls=DjangoJSONEncoder))}
                if response.status_code < 400
                else {'error': response.data.get('detail', 'Similar ticket search is unavailable.')}
            )
            return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
        elif action == 'comment':
            body = (request.POST.get('body') or '').strip()
            if not body:
                messages.error(request, 'Comment text is required.')
            elif request.POST.get('is_internal') == 'on' and _is_requester(membership):
                messages.error(request, 'Your role cannot add internal notes.')
            else:
                is_internal = request.POST.get('is_internal') == 'on'
                TicketComment.objects.create(ticket=ticket, author=request.user, body=body, is_internal=is_internal)
                if ticket.first_response_at is None and not is_internal:
                    ticket.first_response_at = timezone.now()
                    ticket.save(update_fields=['first_response_at', 'updated_at'])
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action='internal_note_added' if is_internal else 'reply_added',
                    new_value={'comment': body[:200]},
                )
                messages.success(request, 'Internal note added.' if is_internal else 'Public reply added.')
        elif action == 'update':
            if not _can_manage_tickets(membership):
                messages.error(request, 'Your role cannot change ticket status, priority, or assignment.')
                return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
            new_status = request.POST.get('status', ticket.status)
            new_priority = request.POST.get('priority', ticket.priority)
            assignee_id = request.POST.get('assigned_agent') or None
            if new_status not in Ticket.Status.values or new_priority not in Ticket.Priority.values:
                messages.error(request, 'Invalid status or priority.')
            elif new_status != ticket.status and new_status not in ALLOWED_STATUS_TRANSITIONS.get(ticket.status, set()):
                messages.error(request, f'Transition from {ticket.get_status_display()} to {new_status} is not allowed.')
            else:
                assignee = None
                if assignee_id:
                    assignee_membership = Membership.objects.filter(
                        organization=membership.organization,
                        user_id=assignee_id,
                        is_active=True,
                    ).first()
                    if assignee_membership is None:
                        messages.error(request, 'Choose an active member of this organization.')
                        return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
                    assignee = assignee_membership.user
                before = {'status': ticket.status, 'priority': ticket.priority, 'assigned_agent': ticket.assigned_agent_id}
                ticket.status = new_status
                ticket.priority = new_priority
                ticket.assigned_agent = assignee
                if new_status == Ticket.Status.RESOLVED and ticket.resolved_at is None:
                    ticket.resolved_at = timezone.now()
                if new_status != Ticket.Status.RESOLVED and new_status != Ticket.Status.CLOSED:
                    ticket.resolved_at = None
                ticket.save()
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action='updated',
                    previous_value=before,
                    new_value={'status': ticket.status, 'priority': ticket.priority, 'assigned_agent': ticket.assigned_agent_id},
                )
                AuditLog.objects.create(organization=membership.organization, actor=request.user, action='ticket.updated', object_type='Ticket', object_id=str(ticket.id))
                messages.success(request, 'Ticket updated.')
        elif action == 'upload':
            if _is_requester(membership) and ticket.requester_id != request.user.id:
                raise Http404
            uploaded = request.FILES.get('file')
            if uploaded is None:
                messages.error(request, 'Choose a file to upload.')
            elif uploaded.size > settings.MAX_UPLOAD_SIZE:
                messages.error(request, 'File exceeds the upload size limit.')
            elif uploaded.content_type not in settings.ALLOWED_UPLOAD_TYPES:
                messages.error(request, 'This file type is not supported.')
            else:
                key = f'organizations/{membership.organization_id}/tickets/{ticket.id}/{Path(uploaded.name).name}'
                saved_name = default_storage.save(key, uploaded)
                uploaded.seek(0)
                attachment = TicketAttachment.objects.create(
                    ticket=ticket,
                    uploaded_by=request.user,
                    file_name=Path(uploaded.name).name,
                    mime_type=uploaded.content_type,
                    size=uploaded.size,
                    checksum=hashlib.sha256(uploaded.read()).hexdigest(),
                    s3_key=saved_name,
                )
                TicketHistory.objects.create(ticket=ticket, actor=request.user, action='attachment_added', new_value={'attachment_id': str(attachment.id), 'file_name': attachment.file_name})
                messages.success(request, 'Attachment uploaded.')
        return redirect('core_ui:ticket-detail', ticket_id=ticket.id)

    ticket = _ticket_queryset(membership.organization).get(pk=ticket_id)
    comments = ticket.comments.select_related('author').order_by('created_at')
    if _is_requester(membership):
        comments = comments.filter(is_internal=False)
    history = ticket.history.select_related('actor').order_by('-created_at')[:40]
    attachments = ticket.attachments.order_by('-created_at')
    member_ids = Membership.objects.filter(organization=membership.organization, is_active=True).values_list('user_id', flat=True)
    assignees = get_user_model().objects.filter(id__in=member_ids, is_active=True).order_by('first_name', 'username')
    analyses = TicketAnalysis.objects.filter(ticket=ticket, organization=membership.organization).order_by('-created_at')[:5]
    watching = ticket.watchers.filter(user=request.user).exists()
    ai_result = request.session.get(f'ui_ticket_ai_{ticket.id}')
    ai_tools = (
        ('ai_rca', 'Root-cause analysis'),
        ('ai_similar', 'Find similar tickets'),
        ('ai_reply', 'Draft a customer reply'),
        ('ai_routing', 'Recommend routing'),
        ('ai_sentiment', 'Analyze sentiment'),
        ('ai_resolution', 'Check resolution confidence'),
    )
    return render(request, 'core_ui/ticket_detail.html', _ui_context(
        request,
        membership,
        ticket=ticket,
        comments=comments,
        history=history,
        attachments=attachments,
        assignees=assignees,
        analyses=analyses,
        ai_result=ai_result,
        ai_tools=ai_tools,
        watching=watching,
        can_manage_tickets=_can_manage_tickets(membership),
        can_view_internal_notes=not _is_requester(membership),
        status_choices=Ticket.Status.choices,
        priority_choices=Ticket.Priority.choices,
    ))


@login_required(login_url='/app/login/')
def ticket_attachment_download(request, ticket_id, attachment_id):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    ticket_queryset = _ticket_queryset(membership.organization)
    if _is_requester(membership):
        ticket_queryset = ticket_queryset.filter(requester=request.user)
    attachment = get_object_or_404(
        TicketAttachment.objects.select_related('ticket'),
        pk=attachment_id,
        ticket_id=ticket_id,
        ticket__organization=membership.organization,
        ticket__is_deleted=False,
        ticket__in=ticket_queryset,
    )
    try:
        return FileResponse(default_storage.open(attachment.s3_key, 'rb'), as_attachment=True, filename=attachment.file_name)
    except (FileNotFoundError, OSError):
        raise Http404('Attachment is unavailable.')


@login_required(login_url='/app/login/')
def knowledge_list(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    documents = KnowledgeDocument.objects.filter(organization=membership.organization, is_deleted=False)
    articles = KnowledgeArticle.objects.filter(organization=membership.organization)
    query = (request.GET.get('q') or '').strip()
    if query:
        documents = documents.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(category__icontains=query))
        articles = articles.filter(Q(title__icontains=query) | Q(content__icontains=query) | Q(category__icontains=query))
    return render(request, 'core_ui/knowledge_list.html', _ui_context(
        request,
        membership,
        documents=documents.order_by('-updated_at')[:100],
        articles=articles.order_by('-updated_at')[:100],
        query=query,
    ))


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def knowledge_upload(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    if request.method == 'POST':
        uploaded = request.FILES.get('file')
        supported = {'.pdf', '.docx', '.txt', '.md'}
        suffix = Path(uploaded.name).suffix.lower() if uploaded else ''
        if uploaded is None:
            messages.error(request, 'Choose a document file.')
        elif suffix not in supported:
            messages.error(request, 'Only PDF, DOCX, TXT, and Markdown files are supported.')
        elif uploaded.size > settings.MAX_UPLOAD_SIZE:
            messages.error(request, 'File exceeds the upload size limit.')
        else:
            safe_name = Path(uploaded.name).name
            key = f'organizations/{membership.organization_id}/knowledge/{safe_name}'
            saved_name = default_storage.save(key, uploaded)
            document = KnowledgeDocument.objects.create(
                organization=membership.organization,
                title=(request.POST.get('title') or Path(safe_name).stem).strip(),
                description=(request.POST.get('description') or '').strip(),
                category=(request.POST.get('category') or '').strip(),
                source_name=safe_name,
                s3_key=saved_name,
                processing_status='queued',
                published=request.POST.get('published') == 'on' and _workspace_admin(membership),
            )
            try:
                from apps.knowledge.tasks import process_knowledge_document

                process_knowledge_document.delay(str(document.id))
            except Exception:
                pass
            messages.success(request, 'Document uploaded and queued for processing.')
            return redirect('core_ui:knowledge-list')

    documents = KnowledgeDocument.objects.filter(organization=membership.organization, is_deleted=False).order_by('-created_at')[:100]
    return render(request, 'core_ui/knowledge_upload.html', _ui_context(request, membership, documents=documents))


@login_required(login_url='/app/login/')
@require_POST
def knowledge_article_create(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    title = (request.POST.get('title') or '').strip()
    content = (request.POST.get('content') or '').strip()
    if not title or not content:
        messages.error(request, 'Article title and content are required.')
    else:
        publish = request.POST.get('is_published') == 'on' and _workspace_admin(membership)
        KnowledgeArticle.objects.create(
            organization=membership.organization,
            title=title,
            content=content,
            category=(request.POST.get('category') or '').strip(),
            is_published=publish,
        )
        if request.POST.get('is_published') == 'on' and not publish:
            messages.info(request, 'Article saved as a draft. An organization administrator must publish it.')
        messages.success(request, 'Knowledge article saved.')
    return redirect('core_ui:knowledge-list')


@login_required(login_url='/app/login/')
@require_POST
def knowledge_article_publish(request, article_id):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    if not _workspace_admin(membership):
        messages.error(request, 'Only organization administrators can publish knowledge articles.')
        return redirect('core_ui:knowledge-list')
    article = get_object_or_404(KnowledgeArticle, pk=article_id, organization=membership.organization)
    article.is_published = not article.is_published
    article.save(update_fields=['is_published', 'updated_at'])
    messages.success(request, 'Article publication status updated.')
    return redirect('core_ui:knowledge-list')


@login_required(login_url='/app/login/')
def incident_clusters(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    clusters = IncidentCluster.objects.filter(organization=membership.organization).order_by('-detected_at')
    return render(request, 'core_ui/incident_clusters.html', _ui_context(request, membership, clusters=clusters))


@login_required(login_url='/app/login/')
@require_POST
def detect_incident_clusters(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    category = (request.POST.get('category') or '').strip()
    if not category:
        messages.error(request, 'Enter a ticket category to scan.')
    else:
        tickets = list(_ticket_queryset(membership.organization).filter(category__iexact=category)[:500])
        if not tickets:
            messages.info(request, f'No tickets were found in {category}.')
        else:
            cluster, _created = IncidentCluster.objects.update_or_create(
                organization=membership.organization,
                title=f'Recurring {category} incidents',
                defaults={
                    'category': category,
                    'ticket_count': len(tickets),
                    'risk_level': 'high' if len(tickets) >= 10 else 'medium',
                    'status': 'active',
                },
            )
            cluster.tickets.set(tickets)
            messages.success(request, f'Cluster updated with {len(tickets)} {category} tickets.')
    return redirect('core_ui:incident-clusters')


@login_required(login_url='/app/login/')
def major_incidents(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    incidents = MajorIncident.objects.filter(organization=membership.organization).select_related('cluster').order_by('-created_at')
    clusters = IncidentCluster.objects.filter(organization=membership.organization, status='active').order_by('-detected_at')
    return render(request, 'core_ui/major_incidents.html', _ui_context(request, membership, incidents=incidents, clusters=clusters))


@login_required(login_url='/app/login/')
@require_POST
def major_incident_create(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    cluster = None
    cluster_id = request.POST.get('cluster_id') or None
    if cluster_id:
        cluster = get_object_or_404(IncidentCluster, pk=cluster_id, organization=membership.organization)
    title = (request.POST.get('title') or (cluster.title if cluster else '')).strip()
    if not title:
        messages.error(request, 'A title or incident cluster is required.')
    else:
        MajorIncident.objects.create(
            organization=membership.organization,
            cluster=cluster,
            title=title,
            summary=(request.POST.get('summary') or '').strip(),
            status='proposed',
        )
        messages.success(request, 'Major incident proposal created for human review.')
    return redirect('core_ui:major-incidents')


@login_required(login_url='/app/login/')
@require_POST
def major_incident_action(request, incident_id):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    incident = get_object_or_404(MajorIncident, pk=incident_id, organization=membership.organization)
    action = request.POST.get('action')
    if action == 'approve':
        broadcast = (request.POST.get('broadcast_message') or '').strip()
        if not _workspace_admin(membership):
            messages.error(request, 'Only an organization administrator can approve a major incident.')
        elif incident.cluster_id and not broadcast:
            messages.error(request, 'A human-reviewed customer message is required to approve this cluster incident.')
        else:
            incident.status = 'approved'
            incident.approved_by = request.user
            incident.save(update_fields=['status', 'approved_by', 'updated_at'])
            AuditLog.objects.create(organization=membership.organization, actor=request.user, action='major_incident.approved', object_type='MajorIncident', object_id=str(incident.id))
            if incident.cluster_id and broadcast:
                affected_tickets = incident.cluster.tickets.filter(organization=membership.organization, is_deleted=False).select_related('requester')
                recipients = set()
                for ticket in affected_tickets:
                    TicketComment.objects.create(ticket=ticket, author=request.user, body=broadcast, is_internal=False)
                    recipients.add(ticket.requester_id)
                from apps.notifications.models import Notification

                for recipient_id in recipients:
                    Notification.objects.create(
                        organization=membership.organization,
                        recipient_id=recipient_id,
                        event_type='major_incident.broadcast',
                        title=f'Update: {incident.title}',
                        body=broadcast[:500],
                        payload={'major_incident_id': str(incident.id), 'cluster_id': str(incident.cluster_id)},
                    )
            messages.success(request, 'Major incident approved.')
    elif action == 'save_post_mortem':
        incident.post_mortem = {
            'incident_summary': (request.POST.get('incident_summary') or '').strip(),
            'business_impact': (request.POST.get('business_impact') or '').strip(),
            'root_cause': (request.POST.get('root_cause') or '').strip(),
            'resolution_steps': (request.POST.get('resolution_steps') or '').strip(),
            'preventive_actions': (request.POST.get('preventive_actions') or '').strip(),
            'lessons_learned': (request.POST.get('lessons_learned') or '').strip(),
            'updated_by': request.user.get_username(),
            'updated_at': timezone.now().isoformat(),
        }
        incident.save(update_fields=['post_mortem', 'updated_at'])
        messages.success(request, 'Post-mortem draft saved.')
    return redirect('core_ui:post-mortem' if action == 'save_post_mortem' else 'core_ui:major-incidents')


@login_required(login_url='/app/login/')
def post_mortem(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    incidents = MajorIncident.objects.filter(organization=membership.organization).select_related('cluster').order_by('-updated_at')
    selected_id = request.GET.get('incident')
    selected = incidents.filter(pk=selected_id).first() if selected_id else incidents.first()
    return render(request, 'core_ui/post_mortem.html', _ui_context(request, membership, incidents=incidents, selected=selected))


@login_required(login_url='/app/login/')
def analytics(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    organization = membership.organization
    tickets = _ticket_queryset(organization)
    durations = [
        max(0, (ticket.resolved_at - ticket.created_at).total_seconds())
        for ticket in tickets.filter(resolved_at__isnull=False)
    ]
    response_durations = [
        max(0, (ticket.first_response_at - ticket.created_at).total_seconds())
        for ticket in tickets.filter(first_response_at__isnull=False)
    ]
    distribution = tickets.values('priority').annotate(count=Count('id')).order_by('priority')
    status_distribution = tickets.values('status').annotate(count=Count('id')).order_by('status')
    average_csat = CSATResponse.objects.filter(organization=organization).aggregate(value=Avg('score'), count=Count('id'))
    range_value = request.GET.get('range', '30')
    range_days = int(range_value) if range_value in {'7', '30', '90'} else 30
    return render(request, 'core_ui/analytics.html', _ui_context(
        request,
        membership,
        total=tickets.count(),
        open_count=tickets.filter(status__in=OPEN_STATUSES).count(),
        resolved_count=tickets.filter(status__in=('resolved', 'closed')).count(),
        high_priority=tickets.filter(priority__in=('high', 'urgent')).count(),
        average_resolution=round(sum(durations) / len(durations)) if durations else None,
        average_response=round(sum(response_durations) / len(response_durations)) if response_durations else None,
        priority_distribution=distribution,
        status_distribution=status_distribution,
        category_distribution=tickets.values('category').annotate(count=Count('id')).order_by('-count')[:10],
        csat_average=round(average_csat['value'], 1) if average_csat['value'] is not None else None,
        csat_count=average_csat['count'],
        range_days=range_days,
        activity_trend=_ticket_activity_trend(tickets, range_days),
    ))


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def csat(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    if request.method == 'POST':
        ticket = get_object_or_404(
            _ticket_queryset(membership.organization),
            pk=request.POST.get('ticket_id'),
            requester=request.user,
            status__in=('resolved', 'closed'),
        )
        try:
            score = int(request.POST.get('score', ''))
        except ValueError:
            score = 0
        if not 1 <= score <= 5:
            messages.error(request, 'Choose a score from 1 to 5.')
        else:
            CSATResponse.objects.update_or_create(
                organization=membership.organization,
                ticket=ticket,
                requester=request.user,
                defaults={'score': score, 'feedback': (request.POST.get('feedback') or '').strip()},
            )
            messages.success(request, 'Thank you for sharing your feedback.')
        return redirect('core_ui:csat')

    responses = CSATResponse.objects.filter(organization=membership.organization).select_related('ticket', 'requester').order_by('-created_at')[:100]
    rated = CSATResponse.objects.filter(organization=membership.organization, requester=request.user).values_list('ticket_id', flat=True)
    awaiting = _ticket_queryset(membership.organization).filter(requester=request.user, status__in=('resolved', 'closed')).exclude(id__in=rated).order_by('-resolved_at')[:50]
    return render(request, 'core_ui/csat.html', _ui_context(request, membership, responses=responses, awaiting=awaiting))


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def ai_classify(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    payload = None
    description = ''
    error = ''
    if request.method == 'POST':
        description = (request.POST.get('description') or '').strip()
        if not description:
            error = 'Enter an incident description to classify.'
        else:
            from apps.ai.views import STRUCTURED_CLASSIFICATION_PROMPT, call_gemini_json
            payload, provider_error = call_gemini_json(f'{STRUCTURED_CLASSIFICATION_PROMPT}\n\nIncident description:\n{description}')
            if provider_error:
                error = provider_error.data.get('detail', 'AI classification is currently unavailable.')
                payload = None
            elif payload:
                ticket_id = request.POST.get('ticket_id')
                if ticket_id:
                    ticket = _ticket_queryset(membership.organization).filter(pk=ticket_id).first()
                    if ticket:
                        TicketAnalysis.objects.create(
                            organization=membership.organization,
                            ticket=ticket,
                            analysis_type='classification',
                            payload=payload,
                            model_name=settings.GEMINI_MODEL,
                            prompt_version='v1',
                        )
    open_tickets = _ticket_queryset(membership.organization).filter(status__in=OPEN_STATUSES).order_by('-created_at')[:100]
    return render(request, 'core_ui/ai_classify.html', _ui_context(
        request,
        membership,
        payload=payload,
        description=description,
        error=error,
        open_tickets=open_tickets,
    ))


def _call_tenant_ai_view(view_class, request, data, files=None, method='post', **view_kwargs):
    from rest_framework.test import APIRequestFactory, force_authenticate

    factory = APIRequestFactory()
    payload = dict(data)
    if files:
        payload.update(files)
    request_method = getattr(factory, method.lower())
    if method.lower() == 'get':
        api_request = request_method(
            '/internal-ui-ai/',
            payload,
            HTTP_X_ORGANIZATION_ID=str(request.session[SESSION_ORGANIZATION_KEY]),
        )
    else:
        api_request = request_method(
            '/internal-ui-ai/',
            payload,
            format='multipart' if files else 'json',
            HTTP_X_ORGANIZATION_ID=str(request.session[SESSION_ORGANIZATION_KEY]),
        )
    force_authenticate(api_request, user=request.user)
    return view_class.as_view()(api_request, **view_kwargs)


def _create_ticket_from_draft(request, organization, draft):
    title = (draft.get('title') or '').strip()[:300]
    description = (draft.get('description') or '').strip()
    category = (draft.get('category') or 'General').strip()[:100]
    priority = draft.get('priority', Ticket.Priority.MEDIUM)
    if not title or not description or priority not in Ticket.Priority.values:
        return None
    with transaction.atomic():
        count = Ticket.objects.select_for_update().filter(organization=organization).count() + 1
        ticket = Ticket.objects.create(
            organization=organization,
            display_id=f'SD-{count:05d}',
            title=title,
            description=description,
            category=category,
            priority=priority,
            severity=draft.get('severity', priority),
            status=Ticket.Status.OPEN,
            requester=request.user,
        )
        TicketHistory.objects.create(ticket=ticket, actor=request.user, action='created', new_value={'status': ticket.status, 'source': 'ai_assistant'})
        AuditLog.objects.create(organization=organization, actor=request.user, action='ticket.created', object_type='Ticket', object_id=str(ticket.id), changes={'source': 'ai_assistant'})
    return ticket


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def ai_conversation(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    history = request.session.get('ui_ai_conversation', [])
    draft = request.session.get('ui_ai_ticket_draft')
    error = ''
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'clear':
            request.session.pop('ui_ai_conversation', None)
            request.session.pop('ui_ai_ticket_draft', None)
            return redirect('core_ui:ai-conversation')
        if action == 'create_ticket' and draft:
            edited = {
                'title': request.POST.get('title', draft.get('title', '')),
                'description': request.POST.get('description', draft.get('description', '')),
                'category': request.POST.get('category', draft.get('category', 'General')),
                'priority': request.POST.get('priority', draft.get('priority', 'medium')),
            }
            ticket = _create_ticket_from_draft(request, membership.organization, edited)
            if ticket is None:
                error = 'Review the ticket title, description, and priority.'
            else:
                request.session.pop('ui_ai_ticket_draft', None)
                messages.success(request, f'{ticket.display_id} was created after your review.')
                return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
        elif action == 'send':
            message = (request.POST.get('message') or '').strip()
            if message:
                response = _call_tenant_ai_view(
                    __import__('apps.ai.views', fromlist=['ConversationalTicketView']).ConversationalTicketView,
                    request,
                    {'message': message, 'history': history[-8:]},
                )
                if response.status_code >= 400:
                    error = response.data.get('detail', 'Assistant could not respond. Please try again.')
                else:
                    result = response.data
                    history = (history + [
                        {'role': 'user', 'text': message},
                        {
                            'role': 'assistant',
                            'text': result.get('assistant_message', ''),
                            'processing_status': result.get('processing_status', ''),
                            'follow_up_questions': result.get('follow_up_questions', []),
                            'knowledge_suggestions': result.get('knowledge_suggestions', []),
                            'duplicate_candidates': result.get('duplicate_candidates', []),
                        },
                    ])[-20:]
                    request.session['ui_ai_conversation'] = history
                    structured_ticket = result.get('structured_ticket')
                    if structured_ticket and result.get('confirmation_required'):
                        draft = structured_ticket
                        request.session['ui_ai_ticket_draft'] = draft
                    else:
                        draft = request.session.get('ui_ai_ticket_draft')
                    request.session.modified = True

    return render(request, 'core_ui/ai_conversation.html', _ui_context(
        request,
        membership,
        conversation=history,
        latest_assistant=next((item for item in reversed(history) if item.get('role') == 'assistant'), {}),
        draft=draft,
        error=error,
    ))


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def ai_voice(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    draft = request.session.get('ui_ai_voice_draft')
    error = ''
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_ticket' and draft:
            edited = {
                'title': request.POST.get('title', draft.get('title', '')),
                'description': request.POST.get('description', draft.get('description', '')),
                'category': request.POST.get('category', draft.get('category', 'General')),
                'priority': request.POST.get('priority', draft.get('priority', 'medium')),
                'severity': draft.get('severity', 'medium'),
            }
            ticket = _create_ticket_from_draft(request, membership.organization, edited)
            if ticket is None:
                error = 'Review the ticket title, description, and priority.'
            else:
                request.session.pop('ui_ai_voice_draft', None)
                messages.success(request, f'{ticket.display_id} was created after you reviewed the transcription.')
                return redirect('core_ui:ticket-detail', ticket_id=ticket.id)
        elif action == 'transcribe':
            audio = request.FILES.get('audio')
            if audio is None:
                error = 'Choose an audio file to transcribe.'
            elif audio.size > settings.MAX_UPLOAD_SIZE:
                error = 'Audio file exceeds the upload limit.'
            else:
                audio.seek(0)
                response = _call_tenant_ai_view(
                    __import__('apps.ai.views', fromlist=['VoiceToTicketView']).VoiceToTicketView,
                    request,
                    {},
                    {'audio': audio},
                )
                if response.status_code >= 400:
                    error = response.data.get('detail', 'Voice transcription failed.')
                else:
                    draft = response.data
                    request.session['ui_ai_voice_draft'] = draft
                    request.session.modified = True

    return render(request, 'core_ui/ai_voice.html', _ui_context(
        request,
        membership,
        draft=draft,
        error=error,
    ))


@login_required(login_url='/app/login/')
def workspace_settings(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    if not _workspace_admin(membership):
        messages.error(request, 'Only organization administrators can manage members.')
        return redirect('core_ui:dashboard')
    members = Membership.objects.filter(organization=membership.organization).select_related('user', 'role').order_by('user__first_name', 'user__username')
    roles = Role.objects.order_by('name')
    verification = EmailVerification.objects.filter(user=request.user).first()
    return render(request, 'core_ui/settings.html', _ui_context(
        request,
        membership,
        members=members,
        roles=roles,
        can_manage=True,
        email_verified=bool(verification and verification.verified_at),
    ))


@login_required(login_url='/app/login/')
@require_POST
def settings_action(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    if not _workspace_admin(membership):
        messages.error(request, 'Only organization administrators can manage members.')
        return redirect('core_ui:dashboard')
    action = request.POST.get('action')
    if action == 'request_verification':
        from apps.accounts.views import EmailVerificationRequestView

        response = _call_tenant_ai_view(EmailVerificationRequestView, request, {})
        if response.status_code >= 400:
            messages.error(request, response.data.get('detail', 'Unable to send verification email.'))
        else:
            messages.success(request, response.data.get('detail', 'Verification email sent.'))
    elif action == 'invite':
        email = (request.POST.get('email') or '').strip().lower()
        role_name = (request.POST.get('role') or 'Support Agent').strip()
        if not email:
            messages.error(request, 'Enter an email address.')
        elif get_user_model().objects.filter(email__iexact=email).exists() and Membership.objects.filter(organization=membership.organization, user__email__iexact=email, is_active=True).exists():
            messages.error(request, 'That user is already an active member.')
        else:
            role, _created = Role.objects.get_or_create(name=role_name)
            token = signing.dumps(
                {'email': email, 'organization_id': str(membership.organization_id), 'purpose': 'invitation'},
                salt='smartdesk.invitation',
            )
            Invitation.objects.update_or_create(
                organization=membership.organization,
                email=email,
                defaults={
                    'role': role,
                    'invited_by': request.user,
                    'token_hash': hashlib.sha256(token.encode()).hexdigest(),
                    'expires_at': timezone.now() + timedelta(days=7),
                    'accepted_at': None,
                },
            )
            send_mail(
                'You have been invited to TriageStrand',
                f'Invitation token: {token}',
                None,
                [email],
                fail_silently=True,
            )
            messages.success(request, f'Invitation sent to {email}.')
    elif action == 'update_member':
        target = Membership.objects.filter(
            pk=request.POST.get('membership_id'),
            organization=membership.organization,
        ).select_related('role').first()
        role = Role.objects.filter(pk=request.POST.get('role_id')).first()
        if target is None or role is None:
            messages.error(request, 'Choose a member and valid role in this organization.')
        elif target.user_id == request.user.id and request.POST.get('is_active') != 'on':
            messages.error(request, 'You cannot deactivate your own membership.')
        else:
            target.role = role
            target.is_active = request.POST.get('is_active') == 'on'
            target.save(update_fields=['role', 'is_active', 'updated_at'])
            AuditLog.objects.create(organization=membership.organization, actor=request.user, action='membership.updated', object_type='Membership', object_id=str(target.id))
            messages.success(request, 'Member access updated.')
    return redirect('core_ui:settings')


@login_required(login_url='/app/login/')
@require_http_methods(['GET', 'POST'])
def notifications(request):
    membership = _require_membership(request)
    if membership is None:
        return redirect('core_ui:organization-select')
    from apps.notifications.models import Notification

    queryset = Notification.objects.filter(organization=membership.organization, recipient=request.user)
    if request.method == 'POST':
        queryset.filter(is_read=False).update(is_read=True)
        messages.success(request, 'Notifications marked as read.')
        return redirect('core_ui:notifications')
    return render(request, 'core_ui/notifications.html', _ui_context(
        request,
        membership,
        notification_list=queryset.order_by('-created_at')[:100],
        unread_count=queryset.filter(is_read=False).count(),
    ))