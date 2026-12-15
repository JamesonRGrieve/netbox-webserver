# SPDX-License-Identifier: AGPL-3.0-or-later
"""Native web-server host-config models. ``WebServer`` is the anchor: an HTTP engine (Apache httpd
or nginx) on a ``dcim.Device`` **or** a ``virtualization.VirtualMachine`` (exactly one), optionally
linked to the ``netbox_services.ServiceInstance`` that deployed it. The virtual hosts it serves
(``VirtualHost``) and the PHP-FPM pools feeding them (``PHPFPMPool``) hang off it.

FKs to core/sibling models use STRING labels ("dcim.Device", "virtualization.VirtualMachine",
"netbox_services.ServiceInstance") — never import those into this module.

SECRET POLICY: a TLS private key is NEVER a field here. ``VirtualHost.cert_ref`` is an OpenBao /
PKI path reference (the netbox-services convention); the key material stays in OpenBao.

WORDPRESS COMPOSE NOTE: the WordPress-hardening knobs that today live on
``netbox_wordpress.WordPressSite`` (``trusted_proxies`` / ``enable_hsts`` for ``mod_remoteip``,
``install_path`` as the docroot, the ``fpm_profile`` tier) are conceptually **web-server** concerns.
They are modeled natively here (on ``VirtualHost`` / ``PHPFPMPool``) so a future integration can link
``WordPressSite`` → ``VirtualHost`` / ``PHPFPMPool`` and read them from this layer. This plugin does
NOT modify netbox-wordpress.
"""

from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel
from .choices import FPMPmChoices, MPMChoices, SSLModeChoices, WebServerEngineChoices


def default_listen_ports():
    """Default HTTP listen port set for a new ``WebServer`` (callable → no shared mutable default)."""
    return [80]


class WebServer(NetBoxModel):
    """A single HTTP engine instance (Apache httpd or nginx). Installed onto exactly one of a
    raw-OS ``dcim.Device`` or a ``virtualization.VirtualMachine`` (enforced by :meth:`clean`),
    optionally the ``netbox_services.ServiceInstance`` it was deployed as. ``mpm`` applies only to
    Apache; ``listen_ports`` is the global bind set (per-vhost ports live on :class:`VirtualHost`)."""

    name = models.CharField(max_length=100, unique=True)
    engine = models.CharField(max_length=16, choices=WebServerEngineChoices)
    version = models.CharField(max_length=32, blank=True, help_text="Engine version target (e.g. 2.4, 1.26).")
    device = models.ForeignKey(
        "dcim.Device",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="web_servers",
    )
    virtual_machine = models.ForeignKey(
        "virtualization.VirtualMachine",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="web_servers",
    )
    service_instance = models.ForeignKey(
        "netbox_services.ServiceInstance",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="web_servers",
        help_text="The netbox-services instance this server was deployed as (composition link).",
    )
    mpm = models.CharField(
        max_length=16,
        choices=MPMChoices,
        default=MPMChoices.EVENT,
        help_text="Apache Multi-Processing Module (ignored for nginx).",
    )
    server_admin = models.EmailField(blank=True, help_text="Apache ServerAdmin contact address.")
    default_docroot = models.CharField(
        max_length=255, default="/var/www/html", help_text="Fallback DocumentRoot for the default vhost."
    )
    listen_ports = ArrayField(
        models.PositiveIntegerField(),
        default=default_listen_ports,
        help_text="Global TCP listen ports (e.g. [80, 443]).",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Web Server"

    def __str__(self):
        return f"{self.name} ({self.engine})"

    def get_absolute_url(self):
        return reverse("plugins:netbox_webserver:webserver", args=[self.pk])

    def get_engine_color(self):
        return WebServerEngineChoices.colors.get(self.engine)

    def get_mpm_color(self):
        return MPMChoices.colors.get(self.mpm)

    @property
    def host(self):
        """The install target — the device or the VM, whichever is set."""
        return self.device or self.virtual_machine

    def clean(self):
        super().clean()
        if bool(self.device_id) == bool(self.virtual_machine_id):
            raise ValidationError("Set exactly one of device or virtual_machine as the host.")


class VirtualHost(NetBoxModel):
    """One ``<VirtualHost>`` / nginx ``server {}`` on a :class:`WebServer`. ``ssl_mode`` selects the
    TLS posture; ``cert_ref`` is an OpenBao / PKI PATH (never key material). ``proxy_pass`` sets a
    reverse-proxy backend; ``trusted_proxies`` are the ``mod_remoteip`` CIDRs that let the real
    client IP through a fronting proxy; ``enable_hsts`` emits the HSTS header (opt-in, cert-confirmed);
    ``custom_directives`` carries an escape-hatch block of raw server config."""

    server = models.ForeignKey(WebServer, on_delete=models.CASCADE, related_name="vhosts")
    server_name = models.CharField(max_length=255, help_text="Primary ServerName / server_name.")
    aliases = ArrayField(
        models.CharField(max_length=255),
        default=list,
        blank=True,
        help_text="ServerAlias / additional server_name entries.",
    )
    docroot = models.CharField(max_length=255, help_text="DocumentRoot / root for this vhost.")
    port = models.PositiveIntegerField(default=80, help_text="Listen port for this vhost.")
    ssl_mode = models.CharField(max_length=16, choices=SSLModeChoices, default=SSLModeChoices.TERMINATE)
    cert_ref = models.CharField(
        max_length=255, blank=True, help_text="OpenBao / PKI path for the TLS cert+key — NEVER the key."
    )
    proxy_pass = models.CharField(
        max_length=255, blank=True, help_text="Reverse-proxy backend URL (ProxyPass / proxy_pass)."
    )
    trusted_proxies = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated mod_remoteip trusted proxy IPs/CIDRs (e.g. the HAProxy IP).",
    )
    enable_hsts = models.BooleanField(
        default=False, help_text="Emit the HSTS header — opt-in, only after the cert chain is confirmed."
    )
    custom_directives = models.CharField(
        max_length=255, blank=True, help_text="Escape-hatch raw directives appended to the vhost block."
    )

    class Meta:
        ordering = ["server", "server_name", "port"]
        verbose_name = "Virtual Host"
        constraints = [
            models.UniqueConstraint(
                fields=["server", "server_name", "port"],
                name="netbox_webserver_virtualhost_unique_server_name_port",
            ),
        ]

    def __str__(self):
        return f"{self.server_name}:{self.port}"

    def get_absolute_url(self):
        return reverse("plugins:netbox_webserver:virtualhost", args=[self.pk])

    def get_ssl_mode_color(self):
        return SSLModeChoices.colors.get(self.ssl_mode)


class PHPFPMPool(NetBoxModel):
    """A PHP-FPM pool on a :class:`WebServer` (an ``mod_proxy_fcgi`` / ``fastcgi_pass`` backend).
    ``pm`` is the process-manager mode; the sizing fields are nullable (NULL = pool/engine default),
    tuned per ``pm``. ``profile`` records the fleet tier (low/medium/high) the sizing was derived
    from — the ``mod_remoteip``/HSTS analogue of the WordPress ``fpm_profile`` knob, modeled here at
    the web-server layer."""

    server = models.ForeignKey(WebServer, on_delete=models.CASCADE, related_name="fpm_pools")
    name = models.CharField(max_length=100, help_text="Pool name (the [pool] section header).")
    pm = models.CharField(max_length=16, choices=FPMPmChoices, default=FPMPmChoices.DYNAMIC)
    max_children = models.PositiveIntegerField(default=16, help_text="pm.max_children.")
    start_servers = models.PositiveIntegerField(
        null=True, blank=True, help_text="pm.start_servers (dynamic; NULL = default)."
    )
    min_spare = models.PositiveIntegerField(
        null=True, blank=True, help_text="pm.min_spare_servers (dynamic; NULL = default)."
    )
    max_spare = models.PositiveIntegerField(
        null=True, blank=True, help_text="pm.max_spare_servers (dynamic; NULL = default)."
    )
    memory_limit = models.CharField(max_length=32, default="256M", help_text="php_admin_value memory_limit.")
    profile = models.CharField(
        max_length=32, blank=True, help_text="Fleet sizing tier (low/medium/high) the pool was tuned to."
    )

    class Meta:
        ordering = ["server", "name"]
        verbose_name = "PHP-FPM Pool"
        constraints = [
            models.UniqueConstraint(fields=["server", "name"], name="netbox_webserver_phpfpmpool_unique_server_name"),
        ]

    def __str__(self):
        return f"{self.server.name}: {self.name}"

    def get_absolute_url(self):
        return reverse("plugins:netbox_webserver:phpfpmpool", args=[self.pk])

    def get_pm_color(self):
        return FPMPmChoices.colors.get(self.pm)
