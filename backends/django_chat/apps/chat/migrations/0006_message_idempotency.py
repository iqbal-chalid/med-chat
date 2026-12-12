from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("chat", "0005_conversationsequence_alter_conversation_options_and_more"),
    ]
    operations = [
        migrations.AddField(
            model_name="message",
            name="client_message_id",
            field=models.UUIDField(blank=True, editable=False, null=True),
        ),
        migrations.AddField(
            model_name="message",
            name="processing_status",
            field=models.CharField(
                choices=[
                    ("PROCESSING", "Processing"),
                    ("COMPLETED", "Completed"),
                    ("FAILED", "Failed"),
                ],
                default="COMPLETED",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="message",
            name="processing_started_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name="message",
            constraint=models.UniqueConstraint(
                condition=Q(client_message_id__isnull=False),
                fields=("conversation", "client_message_id"),
                name="unique_client_message_per_conversation",
            ),
        ),
    ]
