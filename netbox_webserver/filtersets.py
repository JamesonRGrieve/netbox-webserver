# SPDX-License-Identifier: AGPL-3.0-or-later
import django_filters
from dcim.models import Device
from django.db.models import Q
from netbox.filtersets import NetBoxModelFilterSet
from virtualization.models import VirtualMachine
from .choices import FPMPmChoices, MPMChoices, SSLModeChoices, WebServerEngineChoices
from .models import PHPFPMPool, VirtualHost, WebServer

# Explicit FK filters: django-filter does NOT derive `<fk>_id` from a bare FK in Meta.fields, so
# `?server_id=` would be silently ignored. NetBox convention is `<fk>_id` (by PK) + `<fk>` (name).


class _ServerFilterMixin(NetBoxModelFilterSet):
    server_id = django_filters.ModelMultipleChoiceFilter(
        field_name="server", queryset=WebServer.objects.all(), label="Web server (ID)"
    )
    server = django_filters.ModelMultipleChoiceFilter(
        field_name="server__name",
        to_field_name="name",
        queryset=WebServer.objects.all(),
        label="Web server (name)",
    )

    class Meta:
        abstract = True


class WebServerFilterSet(NetBoxModelFilterSet):
    engine = django_filters.MultipleChoiceFilter(choices=WebServerEngineChoices)
    mpm = django_filters.MultipleChoiceFilter(choices=MPMChoices)
    device_id = django_filters.ModelMultipleChoiceFilter(
        field_name="device", queryset=Device.objects.all(), label="Device (ID)"
    )
    virtual_machine_id = django_filters.ModelMultipleChoiceFilter(
        field_name="virtual_machine", queryset=VirtualMachine.objects.all(), label="VM (ID)"
    )

    class Meta:
        model = WebServer
        fields = ["id", "name", "version", "server_admin", "default_docroot", "service_instance_id"]

    def search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(version__icontains=value)
            | Q(server_admin__icontains=value)
            | Q(default_docroot__icontains=value)
        )


class VirtualHostFilterSet(_ServerFilterMixin):
    ssl_mode = django_filters.MultipleChoiceFilter(choices=SSLModeChoices)

    class Meta:
        model = VirtualHost
        fields = ["id", "server_name", "docroot", "port", "cert_ref", "proxy_pass", "trusted_proxies", "enable_hsts"]

    def search(self, queryset, name, value):
        return queryset.filter(
            Q(server_name__icontains=value)
            | Q(docroot__icontains=value)
            | Q(proxy_pass__icontains=value)
            | Q(server__name__icontains=value)
        )


class PHPFPMPoolFilterSet(_ServerFilterMixin):
    pm = django_filters.MultipleChoiceFilter(choices=FPMPmChoices)

    class Meta:
        model = PHPFPMPool
        fields = ["id", "name", "max_children", "start_servers", "min_spare", "max_spare", "memory_limit", "profile"]

    def search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(profile__icontains=value) | Q(server__name__icontains=value)
        )
