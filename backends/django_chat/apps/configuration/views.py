from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AppSetting, LocalizedContent
from .serializers import (
    AppSettingSerializer,
    LocalizedContentSerializer,
)


class AppConfigurationView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        language_code = request.query_params.get("language", "id")

        settings = AppSetting.objects.filter(
            is_active=True,
        )

        localized_contents = LocalizedContent.objects.filter(
            is_active=True,
            language_code=language_code,
        )

        return Response(
            {
                "language": language_code,
                "settings": AppSettingSerializer(
                    settings,
                    many=True,
                ).data,
                "content": LocalizedContentSerializer(
                    localized_contents,
                    many=True,
                ).data,
            }
        )
