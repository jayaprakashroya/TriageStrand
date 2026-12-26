from django.urls import path

from apps.core import ui_views

app_name = 'core_ui'

urlpatterns = [
    path('', ui_views.workspace_home, name='home'),
    path('welcome/', ui_views.landing_page, name='landing'),
    path('login/', ui_views.login_view, name='login'),
    path('register/', ui_views.register_view, name='register'),
    path('logout/', ui_views.logout_view, name='logout'),
    path('organizations/', ui_views.organization_select, name='organization-select'),
    path('dashboard/', ui_views.dashboard, name='dashboard'),
    path('tickets/', ui_views.ticket_list, name='ticket-list'),
    path('tickets/create/', ui_views.ticket_create, name='ticket-create'),
    path('tickets/<uuid:ticket_id>/', ui_views.ticket_detail, name='ticket-detail'),
    path('tickets/<uuid:ticket_id>/attachments/<uuid:attachment_id>/', ui_views.ticket_attachment_download, name='ticket-attachment-download'),
    path('knowledge/', ui_views.knowledge_list, name='knowledge-list'),
    path('knowledge/upload/', ui_views.knowledge_upload, name='knowledge-upload'),
    path('knowledge/articles/create/', ui_views.knowledge_article_create, name='knowledge-article-create'),
    path('knowledge/articles/<uuid:article_id>/publish/', ui_views.knowledge_article_publish, name='knowledge-article-publish'),
    path('incidents/clusters/', ui_views.incident_clusters, name='incident-clusters'),
    path('incidents/clusters/detect/', ui_views.detect_incident_clusters, name='incident-cluster-detect'),
    path('incidents/major/', ui_views.major_incidents, name='major-incidents'),
    path('incidents/major/create/', ui_views.major_incident_create, name='major-incident-create'),
    path('incidents/major/<uuid:incident_id>/', ui_views.major_incident_action, name='major-incident-action'),
    path('incidents/post-mortem/', ui_views.post_mortem, name='post-mortem'),
    path('analytics/', ui_views.analytics, name='analytics'),
    path('csat/', ui_views.csat, name='csat'),
    path('ai/classify/', ui_views.ai_classify, name='ai-classify'),
    path('ai/conversation/', ui_views.ai_conversation, name='ai-conversation'),
    path('ai/voice/', ui_views.ai_voice, name='ai-voice'),
    path('settings/', ui_views.workspace_settings, name='settings'),
    path('settings/actions/', ui_views.settings_action, name='settings-action'),
    path('notifications/', ui_views.notifications, name='notifications'),
]