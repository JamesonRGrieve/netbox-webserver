# SPDX-License-Identifier: AGPL-3.0-or-later
import django_tables2 as tables
from netbox.tables import NetBoxTable, columns
from .models import PHPFPMPool, VirtualHost, WebServer


class WebServerTable(NetBoxTable):
    name = tables.Column(linkify=True)
    engine = columns.ChoiceFieldColumn()
    mpm = columns.ChoiceFieldColumn()
    device = tables.Column(linkify=True)
    virtual_machine = tables.Column(linkify=True)
    service_instance = tables.Column(linkify=True)
    tags = columns.TagColumn(url_name="plugins:netbox_webserver:webserver_list")

    class Meta(NetBoxTable.Meta):
        model = WebServer
        fields = (
            "pk",
            "id",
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
            "created",
            "last_updated",
        )
        default_columns = ("name", "engine", "version", "mpm", "device", "virtual_machine")


class VirtualHostTable(NetBoxTable):
    server = tables.Column(linkify=True)
    server_name = tables.Column(linkify=True)
    ssl_mode = columns.ChoiceFieldColumn()
    enable_hsts = columns.BooleanColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_webserver:virtualhost_list")

    class Meta(NetBoxTable.Meta):
        model = VirtualHost
        fields = (
            "pk",
            "id",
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
            "created",
            "last_updated",
        )
        default_columns = ("server", "server_name", "port", "ssl_mode", "enable_hsts")


class PHPFPMPoolTable(NetBoxTable):
    server = tables.Column(linkify=True)
    name = tables.Column(linkify=True)
    pm = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_webserver:phpfpmpool_list")

    class Meta(NetBoxTable.Meta):
        model = PHPFPMPool
        fields = (
            "pk",
            "id",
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
            "created",
            "last_updated",
        )
        default_columns = ("server", "name", "pm", "max_children", "memory_limit", "profile")
