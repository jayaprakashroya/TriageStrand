from django.test import SimpleTestCase
from unittest.mock import patch

from django.urls import reverse


class HealthEndpointTests(SimpleTestCase):
	def test_root_returns_backend_api_metadata_not_frontend_html(self):
		response = self.client.get(reverse('service-root'))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.json()['service'], 'TriageStrand API')
		self.assertEqual(response['Content-Type'], 'application/json')

	def test_django_frontend_routes_are_not_registered(self):
		for path in ('/app/', '/login/', '/dashboard/'):
			with self.subTest(path=path):
				self.assertEqual(self.client.get(path).status_code, 404)

	def test_render_frontend_can_preflight_api_login(self):
		response = self.client.options(
			'/api/v1/auth/login/',
			HTTP_ORIGIN='https://triagestrand-8.onrender.com',
			HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST',
			HTTP_ACCESS_CONTROL_REQUEST_HEADERS='content-type,authorization,x-organization-id',
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			response['Access-Control-Allow-Origin'],
			'https://triagestrand-8.onrender.com',
		)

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
