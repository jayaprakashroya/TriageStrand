from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from unittest.mock import patch

from apps.ai.models import AIRecommendation, AIRecommendationOutcome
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

	def test_ticket_list_supports_board_view(self):
		self.create_ticket(self.organization, 'SD-00001', 'Board visible ticket')
		self.client.force_login(self.user)
		session = self.client.session
		session['ui_organization_id'] = str(self.organization.id)
		session.save()

		response = self.client.get(reverse('core_ui:ticket-list'), {'view': 'board'})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'kanban-column')
		self.assertContains(response, 'Board visible ticket')

	def test_dashboard_and_analytics_render_real_activity_series(self):
		self.create_ticket(self.organization, 'SD-00001', 'Trend sample ticket')
		self.client.force_login(self.user)
		session = self.client.session
		session['ui_organization_id'] = str(self.organization.id)
		session.save()

		for route in ('core_ui:dashboard', 'core_ui:analytics'):
			response = self.client.get(reverse(route), {'range': '7'})
			self.assertEqual(response.status_code, 200)
			self.assertContains(response, 'Ticket creation trend' if route.endswith('analytics') else 'Ticket volume')
			self.assertEqual(len(response.context['activity_trend']), 7)

	def test_ticket_details_include_advisory_agent_assist_tools(self):
		ticket = self.create_ticket(self.organization, 'SD-00001', 'AI assisted ticket')
		self.client.force_login(self.user)
		session = self.client.session
		session['ui_organization_id'] = str(self.organization.id)
		session.save()

		response = self.client.get(reverse('core_ui:ticket-detail', kwargs={'ticket_id': ticket.id}))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Root-cause analysis')
		self.assertContains(response, 'Draft a customer reply')

	def test_legacy_login_route_opens_django_session_login(self):
		response = self.client.get('/login/')

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Sign in')

	def test_ai_reply_review_records_edited_decision_without_sending(self):
		ticket = self.create_ticket(self.organization, 'SD-00001', 'AI reply review')
		recommendation = AIRecommendation.objects.create(
			organization=self.organization,
			ticket=ticket,
			recommendation_type='reply',
			payload={'draft_reply': 'Initial draft'},
		)
		self.client.force_login(self.user)
		session = self.client.session
		session['ui_organization_id'] = str(self.organization.id)
		session[f'ui_ticket_ai_{ticket.id}'] = {
			'action': 'ai_reply',
			'data': {'recommendation_id': str(recommendation.id), 'draft_reply': 'Initial draft'},
		}
		session.save()

		response = self.client.post(reverse('core_ui:ticket-detail', kwargs={'ticket_id': ticket.id}), {
			'action': 'ai_decision',
			'decision': 'edited',
			'draft_reply': 'Edited draft for human sending',
		})

		self.assertRedirects(response, reverse('core_ui:ticket-detail', kwargs={'ticket_id': ticket.id}), fetch_redirect_response=False)
		outcome = AIRecommendationOutcome.objects.get(recommendation=recommendation)
		self.assertEqual(outcome.decision, 'edited')
		self.assertEqual(outcome.edited_payload['draft_reply'], 'Edited draft for human sending')


class HealthEndpointTests(SimpleTestCase):
	@patch('apps.core.views._database_health_status', return_value='ok')
	def test_health_endpoint_returns_ok_when_database_is_available(self, _mock_health):
		response = self.client.get('/api/v1/health/')

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.json()['status'], 'ok')

	@patch('apps.core.views._database_health_status', return_value='error')
	def test_health_endpoint_returns_service_unavailable_when_database_fails(self, _mock_health):
		response = self.client.get('/api/v1/health/')

		self.assertEqual(response.status_code, 503)
		self.assertEqual(response.json()['status'], 'degraded')
