from django.contrib.auth import authenticate
from rest_framework.permissions import AllowAny
from django.db.models import Q
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import build_model_serializer
from ..metadata import all_metadata, resolve_model, model_metadata
from ..permissions import DjangoStaffPermission
from ..registry import FORM_HANDLERS
from apps.accounts.services import get_account_for_django_user
from apps.accounts.tokens import AccountRefreshToken


class AdminLoginView(APIView):
    """Authenticate an existing Django staff user for the Web Admin client."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        username = str(request.data.get("username", "")).strip()
        password = request.data.get("password", "")

        if not username or not password:
            return Response(
                {"detail": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request=request, username=username, password=password)
        if user is None:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "This account is inactive."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not user.is_staff:
            return Response(
                {"detail": "Staff access is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        account = get_account_for_django_user(user)
        refresh = AccountRefreshToken.for_account(account)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.pk,
                    "username": user.get_username(),
                    "email": user.email,
                    "full_name": user.get_full_name(),
                    "is_superuser": user.is_superuser,
                },
            },
            status=status.HTTP_200_OK,
        )


class AdminCurrentUserView(APIView):
    """Return the linked Django staff identity for an authenticated Admin session."""

    permission_classes = [DjangoStaffPermission]

    def get(self, request):
        user = request.admin_user
        return Response({
            "id": user.pk,
            "username": user.get_username(),
            "email": user.email,
            "full_name": user.get_full_name(),
            "is_superuser": user.is_superuser,
        })


class AdminBaseView(APIView):
    permission_classes = [DjangoStaffPermission]

    @staticmethod
    def django_admin_request(request):
        # ModelAdmin hooks expect a Django auth.User, while API authentication
        # intentionally resolves to the MedChat Account.
        django_request = request._request
        django_request.medchat_account = request.user
        django_request.user = request.admin_user
        return django_request

    def model_access(self, request, model, action):
        return request.admin_user.has_perm(f"{model._meta.app_label}.{action}_{model._meta.model_name}")


class AdminMetadataView(AdminBaseView):
    def get(self, request):
        metadata = all_metadata()
        for app in metadata["apps"].values():
            for item in app["models"]:
                app_label, model_name = item["model"].split(".", 1)
                model, _ = resolve_model(app_label, model_name)
                item["permissions"] = {
                    "view": self.model_access(request, model, "view") or self.model_access(request, model, "change"),
                    "add": self.model_access(request, model, "add"),
                    "change": self.model_access(request, model, "change"),
                    "delete": self.model_access(request, model, "delete"),
                }
        return Response(metadata)


class AdminModelListView(AdminBaseView):
    def get(self, request, app_label, model_name):
        model, model_admin = resolve_model(app_label, model_name)
        if model is None:
            return Response({"detail": "Model not found."}, status=404)
        if not (self.model_access(request, model, "view") or self.model_access(request, model, "change")):
            return Response({"detail": "Permission denied."}, status=403)
        queryset = model_admin.get_queryset(self.django_admin_request(request))
        search = request.query_params.get("search", "").strip()
        if search and model_admin.search_fields:
            query = Q()
            for field in model_admin.search_fields:
                if isinstance(field, str) and not field.startswith("="):
                    query |= Q(**{f"{field.lstrip('^@')}__icontains": search})
            queryset = queryset.filter(query)
        try:
            page = max(int(request.query_params.get("page", 1)), 1)
            page_size = min(max(int(request.query_params.get("page_size", model_admin.list_per_page)), 1), 100)
        except ValueError:
            return Response({"detail": "Invalid pagination parameters."}, status=400)
        total = queryset.count()
        rows = list(queryset[ (page - 1) * page_size : page * page_size ])
        django_request = self.django_admin_request(request)
        display_names = model_admin.get_list_display(django_request)
        fields = []
        for name in display_names:
            try:
                field = model._meta.get_field(name)
            except Exception:
                # Do not invoke arbitrary Python display methods in API serialization.
                continue
            if field.concrete and field.name not in fields:
                fields.append(field.name)
        if model._meta.pk.name not in fields:
            fields.insert(0, model._meta.pk.name)
        data = []
        for obj in rows:
            item = {}
            for name in fields:
                value = getattr(obj, name, None)
                if hasattr(value, "isoformat"):
                    value = value.isoformat()
                elif hasattr(value, "pk"):
                    value = str(value.pk)
                elif value is not None and not isinstance(value, (str, int, float, bool)):
                    value = str(value)
                item[name] = value
            item["__str__"] = str(obj)
            data.append(item)
        return Response({"count": total, "page": page, "page_size": page_size, "results": data})

    def post(self, request, app_label, model_name):
        return self._write(request, app_label, model_name, "add")

    def _write(self, request, app_label, model_name, action):
        model, model_admin = resolve_model(app_label, model_name)
        if model is None:
            return Response({"detail": "Model not found."}, status=404)
        if not self.model_access(request, model, action):
            return Response({"detail": "Permission denied."}, status=403)
        django_request = self.django_admin_request(request)
        serializer_class = build_model_serializer.create(model, model_admin, django_request)
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class AdminModelDetailView(AdminBaseView):
    def _get(self, request, app_label, model_name, pk):
        model, model_admin = resolve_model(app_label, model_name)
        if model is None:
            return None, None, Response({"detail": "Model not found."}, status=404)
        try:
            obj = model_admin.get_queryset(self.django_admin_request(request)).get(pk=pk)
        except (model.DoesNotExist, ValueError, TypeError):
            return model, model_admin, Response({"detail": "Record not found."}, status=404)
        return model, model_admin, obj

    def get(self, request, app_label, model_name, pk):
        model, model_admin, result = self._get(request, app_label, model_name, pk)
        if isinstance(result, Response):
            return result
        if not (self.model_access(request, model, "view") or self.model_access(request, model, "change")):
            return Response({"detail": "Permission denied."}, status=403)
        django_request = self.django_admin_request(request)
        serializer = build_model_serializer.create(model, model_admin, django_request)(result)
        return Response(serializer.data)

    def put(self, request, app_label, model_name, pk):
        return self._update(request, app_label, model_name, pk, partial=False)

    def patch(self, request, app_label, model_name, pk):
        return self._update(request, app_label, model_name, pk, partial=True)

    def _update(self, request, app_label, model_name, pk, partial):
        model, model_admin, obj = self._get(request, app_label, model_name, pk)
        if isinstance(obj, Response):
            return obj
        if not self.model_access(request, model, "change"):
            return Response({"detail": "Permission denied."}, status=403)
        django_request = self.django_admin_request(request)
        serializer = build_model_serializer.create(model, model_admin, django_request)(obj, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, app_label, model_name, pk):
        model, model_admin, obj = self._get(request, app_label, model_name, pk)
        if isinstance(obj, Response):
            return obj
        if not self.model_access(request, model, "delete"):
            return Response({"detail": "Permission denied."}, status=403)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomFormSubmitView(AdminBaseView):
    def post(self, request, form_name):
        metadata = all_metadata()
        form_config = None
        for app in metadata["apps"].values():
            for model in app["models"]:
                candidate = model.get("custom_forms", {}).get(form_name)
                if candidate:
                    form_config = candidate
                    break
        if not form_config:
            return Response({"detail": "Custom form not found."}, status=404)
        permission = form_config.get("permission")
        if permission and not request.admin_user.has_perm(permission):
            return Response({"detail": "Permission denied."}, status=403)
        handler_name = form_config.get("submit_action")
        handler = FORM_HANDLERS.get(handler_name)
        if not handler:
            return Response({"detail": "No server-side handler is registered for this form."}, status=501)
        result = handler(request=request, data=request.data)
        return Response(result if result is not None else {"success": True})
