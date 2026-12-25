from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone

from apps.ai.models import TicketAnalysis, AIRecommendation, AIRecommendationOutcome
from apps.core.models import AuditLog, CSATResponse, UsageRecord
from apps.incidents.models import IncidentCluster, MajorIncident
from apps.knowledge.models import KnowledgeArticle
from apps.notifications.models import Notification
from apps.sla.models import SLAConfiguration, SLAEvent
from apps.tenants.models import (
    Organization,
    Role,
    Membership,
    TenantSubscription,
    TenantCustomField,
)
from apps.tickets.models import (
    Team,
    TeamMembership,
    Ticket,
    TicketComment,
    TicketHistory,
    TicketWatcher,
)


organization, _ = Organization.objects.get_or_create(
    slug="triagestrand-demo",
    defaults={"name": "TriageStrand Demo", "status": "active"},
)

roles = {}
for role_name in (
    "Tenant Admin",
    "Support Agent",
    "Manager / Team Lead",
    "End User / Requester",
):
    roles[role_name], _ = Role.objects.get_or_create(name=role_name)


def get_or_create_user(email, name):
    user = User.objects.filter(username=email).first()
    if user is None:
        user = User.objects.create_user(
            username=email,
            email=email,
            password="StrongPass123!",
            first_name=name,
        )
    return user


admin = get_or_create_user("demo-admin@triagestrand.local", "Demo Admin")
agent = get_or_create_user("demo-agent@triagestrand.local", "Alex Agent")
manager = get_or_create_user("demo-manager@triagestrand.local", "Morgan Manager")
requester = get_or_create_user("demo-user@triagestrand.local", "Taylor User")
agent_two = get_or_create_user("demo-agent2@triagestrand.local", "Jamie Support")
agent_three = get_or_create_user("demo-agent3@triagestrand.local", "Chris Infrastructure")
requester_two = get_or_create_user("demo-user2@triagestrand.local", "Jordan Employee")

Membership.objects.update_or_create(
    organization=organization,
    user=admin,
    defaults={"role": roles["Tenant Admin"], "is_active": True},
)
Membership.objects.update_or_create(
    organization=organization,
    user=agent,
    defaults={"role": roles["Support Agent"], "is_active": True},
)
Membership.objects.update_or_create(
    organization=organization,
    user=manager,
    defaults={"role": roles["Manager / Team Lead"], "is_active": True},
)
Membership.objects.update_or_create(
    organization=organization,
    user=requester,
    defaults={"role": roles["End User / Requester"], "is_active": True},
)
Membership.objects.update_or_create(
    organization=organization,
    user=agent_two,
    defaults={"role": roles["Support Agent"], "is_active": True},
)
Membership.objects.update_or_create(
    organization=organization,
    user=agent_three,
    defaults={"role": roles["Support Agent"], "is_active": True},
)
Membership.objects.update_or_create(
    organization=organization,
    user=requester_two,
    defaults={"role": roles["End User / Requester"], "is_active": True},
)

network_team, _ = Team.objects.get_or_create(
    organization=organization,
    name="Network Operations",
)
infrastructure_team, _ = Team.objects.get_or_create(
    organization=organization,
    name="Infrastructure",
)
support_team, _ = Team.objects.get_or_create(
    organization=organization,
    name="Service Desk",
)

TeamMembership.objects.update_or_create(
    team=network_team,
    user=agent,
    defaults={"expertise": ["VPN", "Firewall", "Network"], "is_available": True},
)
TeamMembership.objects.update_or_create(team=support_team, user=agent_two, defaults={"expertise": ["Windows", "Active Directory", "Endpoint"], "is_available": True})
TeamMembership.objects.update_or_create(team=infrastructure_team, user=agent_three, defaults={"expertise": ["Database", "Linux", "Cloud"], "is_available": True})

TenantSubscription.objects.update_or_create(
    organization=organization,
    defaults={
        "plan": "enterprise",
        "status": "active",
        "billing_cycle": "monthly",
        "usage_limit": 10000,
        "usage_count": 184,
    },
)

Ticket.objects.filter(organization=organization).delete()

vpn_ticket = Ticket.objects.create(
    organization=organization,
    display_id="SD-00001",
    title="Company VPN connection fails for remote users",
    description="Multiple remote employees receive an authentication timeout when connecting to the company VPN.",
    category="Network",
    priority="high",
    severity="high",
    status="open",
    requester=requester,
    assigned_agent=agent,
    assigned_team=network_team,
    sla_deadline=timezone.now() + timedelta(hours=4),
)

database_ticket = Ticket.objects.create(
    organization=organization,
    display_id="SD-00002",
    title="Database timeout on finance reporting system",
    description="The monthly finance report intermittently times out and reports connection pool exhaustion.",
    category="Database",
    priority="urgent",
    severity="critical",
    status="in_progress",
    requester=requester,
    assigned_agent=agent,
    assigned_team=infrastructure_team,
    sla_deadline=timezone.now() + timedelta(hours=2),
)

shared_drive_ticket = Ticket.objects.create(
    organization=organization,
    display_id="SD-00003",
    title="Laptop cannot access shared drive",
    description="A Windows laptop cannot map the finance shared drive after a credential change.",
    category="Access",
    priority="medium",
    severity="medium",
    status="resolved",
    requester=requester,
    assigned_agent=agent,
    assigned_team=support_team,
    resolved_at=timezone.now() - timedelta(days=1),
    sla_deadline=timezone.now() - timedelta(hours=2),
)

pending_ticket = Ticket.objects.create(
    organization=organization,
    display_id="SD-00004",
    title="Email delay affecting the finance team",
    description="Finance users are receiving messages 20 to 30 minutes later than normal.",
    category="Email",
    priority="medium",
    severity="medium",
    status="pending",
    requester=requester_two,
    assigned_agent=agent_two,
    assigned_team=support_team,
    sla_deadline=timezone.now() + timedelta(hours=8),
    custom_fields={"affected_service": "Microsoft 365 Email", "business_impact": "Medium"},
)

new_ticket = Ticket.objects.create(
    organization=organization,
    display_id="SD-00005",
    title="Printer unavailable on the third floor",
    description="Employees cannot print or detect the shared third-floor printer.",
    category="Endpoint",
    priority="low",
    severity="low",
    status="new",
    requester=requester_two,
    assigned_team=support_team,
    sla_deadline=timezone.now() + timedelta(hours=12),
    custom_fields={"affected_service": "Printing", "business_impact": "Low"},
)

closed_ticket = Ticket.objects.create(
    organization=organization,
    display_id="SD-00006",
    title="Password reset for retired account",
    description="A requester needed an account reset after a security lockout.",
    category="Identity",
    priority="low",
    severity="low",
    status="closed",
    requester=requester,
    assigned_agent=agent_two,
    assigned_team=support_team,
    resolved_at=timezone.now() - timedelta(hours=18),
    custom_fields={"affected_service": "Identity", "business_impact": "Low"},
)

TicketComment.objects.create(ticket=vpn_ticket, author=agent, body="Investigating gateway authentication logs and recent network changes.", is_internal=False)
TicketComment.objects.create(ticket=vpn_ticket, author=agent, body="Review gateway certificate and VPN authentication policy.", is_internal=True)
TicketComment.objects.create(ticket=database_ticket, author=agent, body="Database connection pool usage is unusually high during report generation.", is_internal=True)
TicketComment.objects.create(ticket=shared_drive_ticket, author=agent, body="Renewed domain credentials resolved the shared-drive access issue.", is_internal=False)

TicketHistory.objects.create(ticket=vpn_ticket, actor=admin, action="created", new_value={"status": "open"})
TicketHistory.objects.create(ticket=database_ticket, actor=agent, action="assigned", new_value={"assigned_agent": agent.username})
TicketWatcher.objects.get_or_create(ticket=vpn_ticket, user=manager)
TicketWatcher.objects.get_or_create(ticket=database_ticket, user=manager)

article_data = (
    (
        "VPN authentication troubleshooting",
        "1. Confirm gateway connectivity. 2. Verify certificates and authentication policy. 3. Review failed authentication logs.",
        "Network",
        ["VPN", "authentication", "gateway"],
    ),
    (
        "Database connection pool exhaustion",
        "Check active connections, pool limits, long-running queries and report scheduling conflicts.",
        "Database",
        ["Database", "timeout", "pool"],
    ),
    (
        "Restore shared-drive access",
        "Verify network access, renew domain credentials, confirm group membership and remap the verified UNC path.",
        "Access",
        ["Windows", "Shared Drive", "AD"],
    ),
)

for title, content, category, tags in article_data:
    KnowledgeArticle.objects.update_or_create(
        organization=organization,
        title=title,
        defaults={
            "content": content,
            "category": category,
            "tags": tags,
            "is_published": True,
            "is_ai_draft": False,
        },
    )

SLAConfiguration.objects.update_or_create(
    organization=organization,
    priority="urgent",
    defaults={"response_target_minutes": 15, "resolution_target_minutes": 240, "working_hours": {"timezone": "UTC", "days": [1,2,3,4,5]}},
)
SLAConfiguration.objects.update_or_create(
    organization=organization,
    priority="high",
    defaults={"response_target_minutes": 30, "resolution_target_minutes": 480, "working_hours": {"timezone": "UTC", "days": [1,2,3,4,5]}},
)

SLAEvent.objects.update_or_create(
    organization=organization,
    ticket=vpn_ticket,
    defaults={"response_deadline": timezone.now() + timedelta(minutes=30), "resolution_deadline": timezone.now() + timedelta(hours=4)},
)
SLAEvent.objects.update_or_create(
    organization=organization,
    ticket=database_ticket,
    defaults={"response_deadline": timezone.now() + timedelta(minutes=15), "resolution_deadline": timezone.now() + timedelta(hours=2)},
)

cluster, _ = IncidentCluster.objects.update_or_create(
    organization=organization,
    title="Recurring VPN authentication incidents",
    defaults={"category": "Network", "ticket_count": 12, "risk_level": "high", "status": "active", "affected_services": ["VPN Gateway", "Identity Provider"]},
)
cluster.tickets.set([vpn_ticket])

MajorIncident.objects.update_or_create(
    organization=organization,
    title="Remote access authentication outage",
    defaults={
        "summary": "Multiple remote users experienced authentication failures after a gateway policy update.",
        "status": "approved",
        "approved_by": manager,
        "post_mortem": {
            "incident_summary": "Remote VPN authentication outage",
            "business_impact": "Remote employee productivity was degraded",
            "detection_method": "Ticket volume increase and authentication monitoring",
            "preventive_actions": ["Add gateway policy validation", "Improve certificate expiry alerts"],
        },
    },
)

Notification.objects.update_or_create(
    organization=organization,
    recipient=agent,
    event_type="ticket.assigned",
    title="Ticket assigned",
    body="You have been assigned SD-00002.",
    defaults={"payload": {"ticket_id": str(database_ticket.id)}},
)
Notification.objects.update_or_create(
    organization=organization,
    recipient=manager,
    event_type="sla.warning",
    title="SLA risk warning",
    body="SD-00002 is at risk of breaching SLA.",
    defaults={"payload": {"ticket_id": str(database_ticket.id)}},
)

TenantCustomField.objects.update_or_create(organization=organization, key="affected_service", defaults={"name":"Affected Service","field_type":"text","required":True,"choices":[],"is_active":True})
TenantCustomField.objects.update_or_create(organization=organization, key="business_impact", defaults={"name":"Business Impact","field_type":"select","required":False,"choices":["Low","Medium","High","Critical"],"is_active":True})

TicketAnalysis.objects.update_or_create(organization=organization,ticket=database_ticket,analysis_type="classification",defaults={"payload":{"category":"Database","priority":"urgent","severity":"critical","components":["Connection pool","Finance reporting"],"reasoning":"Repeated timeout language and reporting workload indicate database connection pressure."},"model_name":"gemini-3.5-flash","prompt_version":"classification-v1"})
recommendation=AIRecommendation.objects.create(organization=organization,ticket=database_ticket,recommendation_type="rca",payload={"root_causes":["Connection pool exhaustion","Peak report scheduling"]},evidence=[{"source":"Database pool guide","confidence":"evidence-backed"}],confidence_label="high",model_name="gemini-3.5-flash",status="accepted")
AIRecommendationOutcome.objects.update_or_create(recommendation=recommendation,defaults={"actor":agent,"decision":"accepted","resolution_verified":True})
for index in range(4):
    rec=AIRecommendation.objects.create(organization=organization,ticket=[vpn_ticket,database_ticket,pending_ticket,new_ticket][index % 4],recommendation_type=["classification","reply","routing","resolution_confidence"][index],payload={"demo":True,"index":index+1},confidence_label=["medium","high","medium","low"][index],model_name="gemini-3.5-flash",status=["accepted","edited","rejected","accepted"][index])
    AIRecommendationOutcome.objects.update_or_create(recommendation=rec,defaults={"actor":agent,"decision":["accepted","edited","rejected","accepted"][index],"resolution_verified":index%2==0})

UsageRecord.objects.create(organization=organization,provider="gemini",operation="classification",units=520,cost_estimate="0.004200")
UsageRecord.objects.create(organization=organization,provider="minilm",operation="embedding",units=1200,cost_estimate="0.000000")
UsageRecord.objects.create(organization=organization,provider="gemini",operation="rca",units=860,cost_estimate="0.006800")
CSATResponse.objects.update_or_create(organization=organization,ticket=shared_drive_ticket,requester=requester,defaults={"score":5,"feedback":"Resolved quickly and clearly."})
CSATResponse.objects.update_or_create(organization=organization,ticket=closed_ticket,requester=requester,defaults={"score":4,"feedback":"Good support and follow-up."})

print("DEMO_RECORDS_CREATED")
