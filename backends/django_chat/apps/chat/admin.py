import uuid

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import CharField
from django.db.models.functions import Cast

from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "username",
        "title",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "title",
        "account__auth_identities__provider_user_id",
    )

    ordering = ("-updated_at",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        return queryset.select_related("account").prefetch_related(
            "account__auth_identities"
        )

    @admin.display(description="Username")
    def username(self, obj):
        if not obj.account:
            return "-"

        identity = next(
            (
                item
                for item in obj.account.auth_identities.all()
                if item.provider == "django"
            ),
            None,
        )

        if not identity:
            return "Unlinked account"

        User = get_user_model()

        try:
            user = User.objects.filter(pk=identity.provider_user_id).first()
        except (ValueError, TypeError):
            user = None

        if user:
            return user.get_username()

        return "Unlinked account"


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "conversation",
        "content",
        "role",
        "created_at",
    )

    search_fields = ("conversation__title",)

    ordering = ("created_at",)

    def get_search_results(self, request, queryset, search_term):

        queryset, use_distinct = super().get_search_results(
            request,
            queryset,
            search_term,
        )

        if search_term:
            conversation_id_queryset = self.model.objects.annotate(
                conversation_id_text=Cast(
                    "conversation__id",
                    output_field=CharField(),
                )
            ).filter(conversation_id_text__icontains=search_term)

            queryset = queryset | conversation_id_queryset

        return queryset, use_distinct
