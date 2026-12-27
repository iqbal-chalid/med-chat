from django.contrib import admin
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
        model_admin = admin.site._registry.get(model)
        if model_admin is None:
            return False
        django_request = self.django_admin_request(request)
        if action == "view":
            return model_admin.has_view_permission(django_request) or model_admin.has_change_permission(django_request)
        permission_method = getattr(model_admin, f"has_{action}_permission", None)
        return bool(permission_method and permission_method(django_request))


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
                try:
                    field = model._meta.get_field(name)
                except Exception:
                    field = None
                if field is not None and getattr(field, "is_relation", False) and value is not None:
                    value = str(value)
                elif hasattr(value, "isoformat"):
                    value = value.isoformat()
                elif hasattr(value, "pk"):
                    value = str(value.pk)
                elif value is not None and not isinstance(value, (str, int, float, bool)):
                    value = str(value)
                item[name] = value
            item["id"] = obj.pk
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
        form_class = model_admin.get_form(django_request)
        form = form_class(data=request.data, files=request.FILES, instance=None)
        if not form.is_valid():
            return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)
        instance = form.save(commit=False)
        model_admin.save_model(django_request, instance, form, change=False)
        model_admin.save_related(django_request, form, [], change=False)
        model_admin.log_addition(django_request, instance, "Added through MedChat Web Admin")
        serializer_class = build_model_serializer.create(model, model_admin, django_request)
        data = dict(serializer_class(instance).data)
        data["id"] = instance.pk
        data["__str__"] = str(instance)
        return Response(data, status=status.HTTP_201_CREATED)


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
        data = dict(serializer.data)
        data["id"] = result.pk
        data["__str__"] = str(result)
        return Response(data)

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
        form_class = model_admin.get_form(django_request, obj=obj)
        form = form_class(data=request.data, files=request.FILES, instance=obj)
        if not form.is_valid():
            return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)
        instance = form.save(commit=False)
        model_admin.save_model(django_request, instance, form, change=True)
        model_admin.save_related(django_request, form, [], change=True)
        model_admin.log_change(django_request, instance, "Changed through MedChat Web Admin")
        serializer_class = build_model_serializer.create(model, model_admin, django_request)
        data = dict(serializer_class(instance).data)
        data["id"] = instance.pk
        data["__str__"] = str(instance)
        return Response(data)

    def delete(self, request, app_label, model_name, pk):
        model, model_admin, obj = self._get(request, app_label, model_name, pk)
        if isinstance(obj, Response):
            return obj
        if not self.model_access(request, model, "delete"):
            return Response({"detail": "Permission denied."}, status=403)
        django_request = self.django_admin_request(request)
        model_admin.log_deletion(django_request, obj, str(obj))
        model_admin.delete_model(django_request, obj)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminModelChoicesView(AdminBaseView):
    """Return safe, searchable choices for a registered relation field."""

    def get(self, request, app_label, model_name):
        from django.db import models

        model, model_admin = resolve_model(app_label, model_name)
        if model is None:
            return Response({"detail": "Model not found."}, status=404)
        if not (self.model_access(request, model, "view") or self.model_access(request, model, "change")):
            return Response({"detail": "Permission denied."}, status=403)

        field_name = request.query_params.get("field", "")
        try:
            field = model._meta.get_field(field_name)
        except Exception:
            return Response({"detail": "Relation field not found."}, status=404)
        if not isinstance(field, (models.ForeignKey, models.OneToOneField, models.ManyToManyField)):
            return Response({"detail": "The requested field is not a relation."}, status=400)

        related_model = field.remote_field.model
        django_request = self.django_admin_request(request)
        # Prefer the queryset configured by the actual ModelAdmin form field.
        # This preserves custom formfield_for_foreignkey / formfield_for_manytomany restrictions.
        form_class = model_admin.get_form(django_request)
        configured_form_field = form_class.base_fields.get(field_name)
        queryset = getattr(configured_form_field, "queryset", None)
        if queryset is None:
            related_admin = admin.site._registry.get(related_model)
            queryset = related_admin.get_queryset(django_request) if related_admin else related_model._default_manager.all()

        search = request.query_params.get("search", "").strip()
        if search:
            text_fields = [f.name for f in related_model._meta.concrete_fields if isinstance(f, (models.CharField, models.TextField))]
            search_query = Q(pk=search) if search.isdigit() else Q(pk__in=[])
            for name in text_fields:
                search_query |= Q(**{f"{name}__icontains": search})
            queryset = queryset.filter(search_query)

        try:
            limit = min(max(int(request.query_params.get("limit", 200)), 1), 500)
        except ValueError:
            limit = 200
        results = [{"id": obj.pk, "label": str(obj)} for obj in queryset.order_by(related_model._meta.pk.name)[:limit]]
        return Response({"results": results})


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
