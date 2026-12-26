from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.tenants.models import Membership, Organization, Role
from apps.tickets.models import Ticket


class DjangoWorkspaceTests(TestCase):
	def setUp(self):
		User = get_user_model()
		self.user = User.objects.create_user(
			username='agent',
			email='agent@example.test',
			password='strong-test-password',
		)
		self.role = Role.objects.create(name='workspace-test-agent')
		self.organization = Organization.objects.create(name='Northwind Support', slug='northwind-support')
		Membership.objects.create(
			organization=self.organization,
			user=self.user,
			role=self.role,
			is_active=True,
		)

	def create_ticket(self, organization, display_id, title):
		return Ticket.objects.create(
			organization=organization,
			display_id=display_id,
			title=title,
			description='Workspace test ticket',
			requester=self.user,
		)

	def test_login_uses_django_session_and_selects_single_organization(self):
		response = self.client.post(reverse('core_ui:login'), {
			'username': 'agent@example.test',
			'password': 'strong-test-password',
		})

		self.assertRedirects(response, reverse('core_ui:dashboard'))
		self.assertIn('_auth_user_id', self.client.session)
		self.assertEqual(
			self.client.session['ui_organization_id'],
			str(self.organization.id),
		)

	def test_ticket_list_is_limited_to_the_selected_organization(self):
		self.create_ticket(self.organization, 'SD-00001', 'Visible organization ticket')
		other_organization = Organization.objects.create(name='Contoso Support', slug='contoso-support')
		self.create_ticket(other_organization, 'SD-00002', 'Hidden other-tenant ticket')
		self.client.force_login(self.user)
		session = self.client.session
		session['ui_organization_id'] = str(self.organization.id)
		session.save()

		response = self.client.get(reverse('core_ui:ticket-list'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Visible organization ticket')
		self.assertNotContains(response, 'Hidden other-tenant ticket')

	def test_ticket_list_requires_an_authenticated_session(self):
		response = self.client.get(reverse('core_ui:ticket-list'))

		self.assertRedirects(response, f"{reverse('core_ui:login')}?next={reverse('core_ui:ticket-list')}")
