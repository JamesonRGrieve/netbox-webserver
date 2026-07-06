# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored initial migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_webserver --check --dry-run   (on a dev/ephemeral NetBox)
# Re-confirm against the pinned NetBox 4.6: the WebServer FK targets (dcim.device,
# virtualization.virtualmachine, netbox_services.serviceinstance) and the ArrayField defaults.
import django.contrib.postgres.fields
import django.db.models.deletion
import netbox_webserver.models
import taggit.managers
import utilities.json
from django.db import migrations, models

_BASE = [
    ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
    ("created", models.DateTimeField(auto_now_add=True, blank=True, null=True)),
    ("last_updated", models.DateTimeField(auto_now=True, blank=True, null=True)),
    ("custom_field_data", models.JSONField(blank=True, default=dict, encoder=utilities.json.CustomFieldJSONEncoder)),
]
_TAGS = ("tags", taggit.managers.TaggableManager(through="extras.TaggedItem", to="extras.Tag"))


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("dcim", "0001_initial"),
        ("extras", "0001_initial"),
        ("virtualization", "0001_virtualization"),
        # WebServer.service_instance FKs netbox_services.ServiceInstance — its table must exist.
        ("netbox_services", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="WebServer",
            fields=[
                *_BASE,
                ("name", models.CharField(max_length=100, unique=True)),
                ("engine", models.CharField(max_length=16)),
                ("version", models.CharField(blank=True, max_length=32)),
                ("mpm", models.CharField(default="event", max_length=16)),
                ("server_admin", models.EmailField(blank=True, max_length=254)),
                ("default_docroot", models.CharField(default="/var/www/html", max_length=255)),
                ("listen_ports", django.contrib.postgres.fields.ArrayField(base_field=models.PositiveIntegerField(), default=netbox_webserver.models.default_listen_ports, size=None)),
                ("device", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="web_servers", to="dcim.device")),
                ("virtual_machine", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="web_servers", to="virtualization.virtualmachine")),
                ("service_instance", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="web_servers", to="netbox_services.serviceinstance")),
                _TAGS,
            ],
            options={"verbose_name": "Web Server", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="VirtualHost",
            fields=[
                *_BASE,
                ("server_name", models.CharField(max_length=255)),
                ("aliases", django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=255), blank=True, default=list, size=None)),
                ("docroot", models.CharField(max_length=255)),
                ("port", models.PositiveIntegerField(default=80)),
                ("ssl_mode", models.CharField(default="terminate", max_length=16)),
                ("cert_ref", models.CharField(blank=True, max_length=255)),
                ("proxy_pass", models.CharField(blank=True, max_length=255)),
                ("trusted_proxies", models.CharField(blank=True, max_length=255)),
                ("enable_hsts", models.BooleanField(default=False)),
                ("custom_directives", models.CharField(blank=True, max_length=255)),
                ("server", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="vhosts", to="netbox_webserver.webserver")),
                _TAGS,
            ],
            options={
                "verbose_name": "Virtual Host",
                "ordering": ["server", "server_name", "port"],
                "constraints": [models.UniqueConstraint(fields=("server", "server_name", "port"), name="netbox_webserver_virtualhost_unique_server_name_port")],
            },
        ),
        migrations.CreateModel(
            name="PHPFPMPool",
            fields=[
                *_BASE,
                ("name", models.CharField(max_length=100)),
                ("pm", models.CharField(default="dynamic", max_length=16)),
                ("max_children", models.PositiveIntegerField(default=16)),
                ("start_servers", models.PositiveIntegerField(blank=True, null=True)),
                ("min_spare", models.PositiveIntegerField(blank=True, null=True)),
                ("max_spare", models.PositiveIntegerField(blank=True, null=True)),
                ("memory_limit", models.CharField(default="256M", max_length=32)),
                ("profile", models.CharField(blank=True, max_length=32)),
                ("server", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="fpm_pools", to="netbox_webserver.webserver")),
                _TAGS,
            ],
            options={
                "verbose_name": "PHP-FPM Pool",
                "ordering": ["server", "name"],
                "constraints": [models.UniqueConstraint(fields=("server", "name"), name="netbox_webserver_phpfpmpool_unique_server_name")],
            },
        ),
    ]
