"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.conf import settings
from django.conf.urls.static import static

from apps.accounts.views import (
    RegisterOrganizationView, OrganizationsView, CurrentUserView,
    PasswordResetRequestView, PasswordResetConfirmView, LoginView,
    InviteUserView, AcceptInvitationView, UserManagementView,
    EmailVerificationRequestView, EmailVerificationConfirmView,
)
from apps.tickets.views import TicketViewSet
from apps.knowledge.views import KnowledgeDocumentViewSet, KnowledgeArticleViewSet, KnowledgeSearchView
from apps.ai.views import (
    ClassifyTicketView, RecommendationOutcomeView, AnalyzeTicketView,
    SimilarTicketsView, ReplyGeneratorView, RoutingRecommendationView,
    SentimentAnalysisView, ConversationalTicketView, ResolutionConfidenceView,
    KnowledgeDraftView, VoiceToTicketView,
)
from apps.analytics.views import AnalyticsOverviewView
from apps.incidents.views import IncidentClusterView, MajorIncidentView
from apps.notifications.views import NotificationListView
from apps.sla.views import SLARiskView
from apps.core.views import CSATView, HealthView
from apps.core.ui_views import landing_page
from apps.tenants.views import TenantSubscriptionView, TenantCustomFieldView

router = DefaultRouter()
router.register(r'tickets', TicketViewSet, basename='ticket')
router.register(r'knowledge/documents', KnowledgeDocumentViewSet, basename='knowledge-document')
router.register(r'knowledge/articles', KnowledgeArticleViewSet, basename='knowledge-article')

urlpatterns = [
    path('', landing_page, name='landing'),
    path('app/', include('apps.core.ui_urls')),
    # Keep the former React client URLs available while the Django UI becomes canonical.
    path('', include(('apps.core.ui_urls', 'core_ui'), namespace='legacy_ui')),
    path('ai/conversation/', RedirectView.as_view(url='/app/ai/conversation/', permanent=False)),
    path('ai/voice/', RedirectView.as_view(url='/app/ai/voice/', permanent=False)),
    path('ai/', RedirectView.as_view(url='/app/ai/classify/', permanent=False)),
    path('incident-intelligence/', RedirectView.as_view(url='/app/incidents/clusters/', permanent=False)),
    path('major-incidents/', RedirectView.as_view(url='/app/incidents/major/', permanent=False)),
    path('admin/', admin.site.urls),
    path('api/v1/auth/register/', RegisterOrganizationView.as_view()),
    path('api/v1/auth/login/', LoginView.as_view()),
    path('api/v1/auth/refresh/', TokenRefreshView.as_view()),
    path('api/v1/auth/logout/', TokenBlacklistView.as_view()),
    path('api/v1/users/me/', CurrentUserView.as_view()),
    path('api/v1/organizations/', OrganizationsView.as_view()),
    path('api/v1/ai/classify/', ClassifyTicketView.as_view()),
    path('api/v1/ai/recommendations/<uuid:recommendation_id>/outcome/', RecommendationOutcomeView.as_view()),
    path('api/v1/knowledge/search/', KnowledgeSearchView.as_view({'post': 'search'})),
    path('api/v1/', include(router.urls)),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/v1/analytics/overview/', AnalyticsOverviewView.as_view()),
    path('api/v1/incidents/clusters/', IncidentClusterView.as_view()),
    path('api/v1/incidents/major/', MajorIncidentView.as_view()),
    path('api/v1/notifications/', NotificationListView.as_view()),
    path('api/v1/sla/risks/', SLARiskView.as_view()),
    path('api/v1/auth/password-reset/request/', PasswordResetRequestView.as_view()),
    path('api/v1/auth/password-reset/confirm/', PasswordResetConfirmView.as_view()),
    path('api/v1/auth/invitations/', InviteUserView.as_view()),
    path('api/v1/auth/invitations/accept/', AcceptInvitationView.as_view()),
    path('api/v1/users/', UserManagementView.as_view()),
    path('api/v1/ai/analyze/', AnalyzeTicketView.as_view()),
    path('api/v1/ai/similar/<uuid:ticket_id>/', SimilarTicketsView.as_view()),
    path('api/v1/ai/reply/', ReplyGeneratorView.as_view()),
    path('api/v1/ai/routing/', RoutingRecommendationView.as_view()),
    path('api/v1/ai/sentiment/', SentimentAnalysisView.as_view()),
    path('api/v1/ai/conversation/', ConversationalTicketView.as_view()),
    path('api/v1/ai/resolution-confidence/', ResolutionConfidenceView.as_view()),
    path('api/v1/ai/knowledge-draft/', KnowledgeDraftView.as_view()),
    path('api/v1/ai/voice-to-ticket/', VoiceToTicketView.as_view()),
    path('api/v1/ai/voice/', VoiceToTicketView.as_view()),
    path('api/v1/auth/email-verification/request/', EmailVerificationRequestView.as_view()),
    path('api/v1/auth/email-verification/confirm/', EmailVerificationConfirmView.as_view()),
    path('api/v1/csat/', CSATView.as_view()),
    path('api/v1/health/', HealthView.as_view()),
    path('api/v1/organizations/subscription/', TenantSubscriptionView.as_view()),
    path('api/v1/organizations/custom-fields/', TenantCustomFieldView.as_view()),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
