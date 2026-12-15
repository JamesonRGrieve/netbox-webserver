# SPDX-License-Identifier: AGPL-3.0-or-later
from dcim.api.serializers import DeviceSerializer
from netbox.api.serializers import NetBoxModelSerializer
from netbox_services.api.serializers import ServiceInstanceSerializer
from rest_framework import serializers
from virtualization.api.serializers import VirtualMachineSerializer
from ..models import PHPFPMPool, VirtualHost, WebServer


class WebServerSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_webserver-api:webserver-detail")
    device = DeviceSerializer(nested=True, required=False, allow_null=True)
    virtual_machine = VirtualMachineSerializer(nested=True, required=False, allow_null=True)
    service_instance = ServiceInstanceSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = WebServer
        fields = [
            "id",
            "url",
            "display",
            "name",
            "engine",
            "version",
            "mpm",
            "server_admin",
            "default_docroot",
            "listen_ports",
            "device",
            "virtual_machine",
            "service_instance",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        ]
        brief_fields = ["id", "url", "display", "name", "engine", "version"]


class VirtualHostSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_webserver-api:virtualhost-detail")
    server = WebServerSerializer(nested=True)

    class Meta:
        model = VirtualHost
        fields = [
            "id",
            "url",
            "display",
            "server",
            "server_name",
            "aliases",
            "docroot",
            "port",
            "ssl_mode",
            "cert_ref",
            "proxy_pass",
            "trusted_proxies",
            "enable_hsts",
            "custom_directives",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        ]
        brief_fields = ["id", "url", "display", "server", "server_name", "port"]


class PHPFPMPoolSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_webserver-api:phpfpmpool-detail")
    server = WebServerSerializer(nested=True)

    class Meta:
        model = PHPFPMPool
        fields = [
            "id",
            "url",
            "display",
            "server",
            "name",
            "pm",
            "max_children",
            "start_servers",
            "min_spare",
            "max_spare",
            "memory_limit",
            "profile",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        ]
        brief_fields = ["id", "url", "display", "server", "name", "pm"]
