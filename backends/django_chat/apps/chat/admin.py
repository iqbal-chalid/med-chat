import hashlib

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.humanize.templatetags.humanize import naturaltime
from django.db.models import CharField, Count, IntegerField, OuterRef, Subquery
from django.db.models.functions import Cast
from django.urls import reverse
from django.utils.formats import date_format
from django.utils.html import format_html

from .models import Conversation, Message


def get_conversation_colors(conversation_id):
    """Return consistent colors for a conversation."""
    digest = hashlib.sha256(str(conversation_id).encode("utf-8")).hexdigest()

    hue = int(digest[:8], 16) / 0xFFFFFFFF * 360

    return (
        f"hsl({hue:.3f}, 70%, 92%)",
        f"hsl({hue:.3f}, 55%, 32%)",
    )


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "username",
        "conversation_display",
        "message_count_display",
    )

    search_fields = (
        "title",
        "account__auth_identities__provider_user_id",
    )

    ordering = ("-updated_at",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        message_count = (
            Message.objects.filter(conversation_id=OuterRef("pk"))
            .values("conversation_id")
            .annotate(total=Count("pk"))
            .values("total")[:1]
        )

        return (
            queryset.select_related("account")
            .prefetch_related("account__auth_identities")
            .annotate(
                message_count=Subquery(
                    message_count,
                    output_field=IntegerField(),
                )
            )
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

    @admin.display(description="Conversation", ordering="title")
    def conversation_display(self, obj):
        title = obj.title or "Untitled conversation"

        return format_html(
            '<div style="color: var(--link-fg, #447e9b); '
            "font-size: inherit; font-weight: normal; "
            'text-decoration: none; margin-bottom: 8px;">'
            "{}</div>"
            '<div style="display: flex; align-items: center; '
            'gap: 8px; flex-wrap: wrap; font-size: 12px;">'
            '<span style="color: #6b7280;">Created:</span>'
            "<span>{}</span>"
            '<span style="color: #9ca3af;">&middot;</span>'
            '<span style="color: #6b7280;">Updated:</span>'
            "<span>{}</span>"
            "</div>",
            title,
            date_format(obj.created_at, "DATETIME_FORMAT"),
            date_format(obj.updated_at, "DATETIME_FORMAT"),
        )

    @admin.display(description="Messages", ordering="message_count")
    def message_count_display(self, obj):
        count = obj.message_count or 0

        return format_html(
            '<span style="display: inline-block; '
            "min-width: 28px; text-align: center; "
            "padding: 4px 9px; border-radius: 999px; "
            "background-color: #f3f4f6; color: #4b5563; "
            'font-size: 12px; font-weight: 600;">'
            "{}</span>",
            count,
        )


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):

    list_display = (
        "short_id",
        "message_display",
    )

    list_display_links = None

    search_fields = (
        "conversation__title",
        "content",
    )

    ordering = ("created_at",)

    @admin.display(description="ID")
    def short_id(self, obj):
        change_url = reverse(
            f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change",
            args=[obj.pk],
        )

        background, foreground = get_conversation_colors(obj.conversation_id)

        return format_html(
            '<a href="{}" style="display: inline-block; '
            "padding: 4px 10px; border-radius: 999px; "
            "background-color: {}; color: {}; "
            "font-size: 12px; font-weight: 600; "
            'text-decoration: none; white-space: nowrap;">'
            "{}</a>",
            change_url,
            background,
            foreground,
            f"{str(obj.pk)[:9]}...",
        )

    @admin.display(description="Message", ordering="created_at")
    def message_display(self, obj):
        title = obj.conversation.title or "Untitled conversation"
        content = obj.content or "(empty message)"

        role_styles = {
            Message.Role.USER: ("#DBEAFE", "#1D4ED8"),
            Message.Role.ASSISTANT: ("#DCFCE7", "#15803D"),
            Message.Role.SYSTEM: ("#F3F4F6", "#4B5563"),
        }

        background, color = role_styles.get(
            obj.role,
            ("#F3F4F6", "#4B5563"),
        )

        return format_html(
            '<div style="display: flex; justify-content: space-between; '
            'align-items: center; gap: 12px; margin-bottom: 8px;">'
            '<span style="color: var(--link-fg, #447e9b); '
            "text-decoration: none; font-size: 12px; "
            'font-weight: 500;">{}</span>'
            '<span style="display: inline-block; padding: 4px 12px; '
            "border-radius: 999px; background-color: {}; color: {}; "
            'font-size: 12px; font-weight: 600; white-space: nowrap;">'
            "{}</span>"
            "</div>"
            '<div style="white-space: pre-wrap; overflow-wrap: anywhere; '
            'line-height: 1.5; margin-bottom: 12px;">{}</div>'
            '<div style="display: flex; align-items: center; gap: 8px; '
            'font-size: 12px; white-space: nowrap;">'
            "<span>{}</span>"
            '<span style="color: #9ca3af;">&middot;</span>'
            '<span style="display: inline-block; padding: 3px 9px; '
            "border-radius: 999px; background-color: #f3f4f6; "
            'color: #4b5563; font-size: 11px; font-weight: 500;">'
            "{}</span>"
            "</div>",
            title,
            background,
            color,
            obj.get_role_display(),
            content,
            date_format(obj.created_at, "DATETIME_FORMAT"),
            naturaltime(obj.created_at),
        )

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
