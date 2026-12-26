from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.demo_data import seed_tenant_demo_data
from apps.tenants.models import Membership, Organization, Role
from apps.tickets.models import TeamMembership, Ticket


DEMO_PASSWORD = 'StrongPass123!'

DEMO_USERS = (
    ('demo-admin@triagestrand.local', 'Demo', 'Admin', 'Tenant Admin'),
    ('demo-manager@triagestrand.local', 'Morgan', 'Manager', 'Manager / Team Lead'),
    ('demo-agent@triagestrand.local', 'Alex', 'Agent', 'Support Agent'),
    ('demo-agent2@triagestrand.local', 'Jamie', 'Support', 'Support Agent'),
    ('demo-agent3@triagestrand.local', 'Chris', 'Infrastructure', 'Support Agent'),
    ('demo-user@triagestrand.local', 'Taylor', 'User', 'End User / Requester'),
    ('demo-user2@triagestrand.local', 'Jordan', 'Employee', 'End User / Requester'),
)


class Command(BaseCommand):
    help = 'Create or refresh a single-organization demo workspace and role-based demo accounts.'

    @transaction.atomic
    def handle(self, *args, **options):
        organization, _ = Organization.objects.update_or_create(
            slug='triagestrand-demo',
            defaults={'name': 'TriageStrand Demo', 'status': 'active', 'is_deleted': False},
        )

        roles = {
            name: Role.objects.get_or_create(name=name)[0]
            for name in {entry[3] for entry in DEMO_USERS}
        }

        users = {}
        for email, first_name, last_name, role_name in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=email,
                defaults={
                    'email': email,
                    'first_name': first_name,
                    'last_name': last_name,
                    'is_active': True,
                },
            )
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            user.is_active = True
            user.set_password(DEMO_PASSWORD)
            user.save()
            users[email] = user
            Membership.objects.update_or_create(
                organization=organization,
                user=user,
                defaults={'role': roles[role_name], 'is_active': True, 'invitation_status': 'accepted'},
            )

        admin = users['demo-admin@triagestrand.local']
        manager = users['demo-manager@triagestrand.local']
        agents = [
            users['demo-agent@triagestrand.local'],
            users['demo-agent2@triagestrand.local'],
            users['demo-agent3@triagestrand.local'],
        ]
        requesters = [
            users['demo-user@triagestrand.local'],
            users['demo-user2@triagestrand.local'],
        ]

        seed_tenant_demo_data(organization, requesters[0])

        team_names = ('Network Operations', 'Service Desk', 'Infrastructure')
        expertise = (
            ['VPN', 'Firewall', 'Network'],
            ['Windows', 'Active Directory', 'Endpoint'],
            ['Database', 'Linux', 'Cloud'],
        )
        teams = {team.name: team for team in organization.teams.filter(name__in=team_names)}
        for team_name, agent, skills in zip(team_names, agents, expertise):
            TeamMembership.objects.update_or_create(
                team=teams[team_name],
                user=agent,
                defaults={'expertise': skills, 'is_available': True},
            )

        ticket_assignments = (
            ('SD-00001', requesters[0], agents[0]),
            ('SD-00002', requesters[1], agents[2]),
            ('SD-00003', requesters[0], agents[1]),
            ('SD-00004', requesters[1], agents[1]),
            ('SD-00005', requesters[0], None),
            ('SD-00006', requesters[1], agents[1]),
        )
        for display_id, requester, agent in ticket_assignments:
            Ticket.objects.filter(organization=organization, display_id=display_id).update(
                requester=requester,
                assigned_agent=agent,
            )

        self.stdout.write(self.style.SUCCESS(f'Demo organization ready: {organization.name}'))
        self.stdout.write(f'Organization slug: {organization.slug}')
        self.stdout.write(f'Demo password for all accounts: {DEMO_PASSWORD}')
        self.stdout.write('Accounts:')
        for email, first_name, last_name, role_name in DEMO_USERS:
            self.stdout.write(f'  {role_name}: {email}')
        self.stdout.write('Manager: Morgan Manager (demo-manager@triagestrand.local)')
        self.stdout.write(f'Sample tickets: {Ticket.objects.filter(organization=organization).count()}')
