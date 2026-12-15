# SPDX-License-Identifier: AGPL-3.0-or-later
from dcim.models import Device
from django import forms
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from utilities.forms.fields import DynamicModelChoiceField, DynamicModelMultipleChoiceField, TagFilterField
from utilities.forms.rendering import FieldSet
from virtualization.models import VirtualMachine
from .choices import FPMPmChoices, MPMChoices, SSLModeChoices, WebServerEngineChoices
from .models import PHPFPMPool, VirtualHost, WebServer


class WebServerForm(NetBoxModelForm):
    device = DynamicModelChoiceField(queryset=Device.objects.all(), required=False)
    virtual_machine = DynamicModelChoiceField(queryset=VirtualMachine.objects.all(), required=False)

    fieldsets = (
        FieldSet("name", "engine", "version", name="Server"),
        FieldSet("mpm", "server_admin", "default_docroot", "listen_ports", name="Global tuning"),
        FieldSet("device", "virtual_machine", "service_instance", name="Host"),
    )

    class Meta:
        model = WebServer
        fields = [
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
        ]


class VirtualHostForm(NetBoxModelForm):
    server = DynamicModelChoiceField(queryset=WebServer.objects.all())

    fieldsets = (
        FieldSet("server", "server_name", "aliases", "docroot", "port", name="Virtual host"),
        FieldSet("ssl_mode", "cert_ref", "enable_hsts", name="TLS"),
        FieldSet("proxy_pass", "trusted_proxies", "custom_directives", name="Proxy / directives"),
    )

    class Meta:
        model = VirtualHost
        fields = [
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
        ]


class PHPFPMPoolForm(NetBoxModelForm):
    server = DynamicModelChoiceField(queryset=WebServer.objects.all())

    fieldsets = (
        FieldSet("server", "name", "pm", "profile", name="Pool"),
        FieldSet("max_children", "start_servers", "min_spare", "max_spare", "memory_limit", name="Sizing"),
    )

    class Meta:
        model = PHPFPMPool
        fields = [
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
        ]


class WebServerFilterForm(NetBoxModelFilterSetForm):
    model = WebServer
    engine = forms.MultipleChoiceField(choices=WebServerEngineChoices, required=False)
    mpm = forms.MultipleChoiceField(choices=MPMChoices, required=False)
    device_id = DynamicModelMultipleChoiceField(queryset=Device.objects.all(), required=False, label="Device")
    virtual_machine_id = DynamicModelMultipleChoiceField(
        queryset=VirtualMachine.objects.all(), required=False, label="VM"
    )
    tag = TagFilterField(WebServer)


class VirtualHostFilterForm(NetBoxModelFilterSetForm):
    model = VirtualHost
    server_id = DynamicModelMultipleChoiceField(queryset=WebServer.objects.all(), required=False, label="Web server")
    ssl_mode = forms.MultipleChoiceField(choices=SSLModeChoices, required=False)
    enable_hsts = forms.NullBooleanField(required=False)
    tag = TagFilterField(VirtualHost)


class PHPFPMPoolFilterForm(NetBoxModelFilterSetForm):
    model = PHPFPMPool
    server_id = DynamicModelMultipleChoiceField(queryset=WebServer.objects.all(), required=False, label="Web server")
    pm = forms.MultipleChoiceField(choices=FPMPmChoices, required=False)
    tag = TagFilterField(PHPFPMPool)
