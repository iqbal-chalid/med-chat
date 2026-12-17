from django.urls import path

from .views import (
    ConversationListCreateView,
    ConversationDetailView,
    MessageListCreateView,
    MessageDetailView,
    ConversationAppointmentEventView,
)

urlpatterns = [
    path(
        "conversations/",
        ConversationListCreateView.as_view(),
        name="conversation-list-create",
    ),
    path(
        "conversations/<uuid:pk>/",
        ConversationDetailView.as_view(),
        name="conversation-detail",
    ),
    path(
        "conversations/<uuid:conversation_id>/messages/",
        MessageListCreateView.as_view(),
        name="message-list-create",
    ),
    path(
        "conversations/<uuid:conversation_id>/appointment-events/",
        ConversationAppointmentEventView.as_view(),
        name="conversation-appointment-event",
    ),
    path(
        "messages/<uuid:pk>/",
        MessageDetailView.as_view(),
        name="message-detail",
    ),
]
