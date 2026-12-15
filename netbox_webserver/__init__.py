# SPDX-License-Identifier: AGPL-3.0-or-later
"""netbox-webserver: NetBox as the native source of truth for **web-server host config** — which
HTTP engine (Apache httpd / nginx) at which version runs on which host, its global tuning
(Apache MPM, default docroot, listen ports, ServerAdmin), the **virtual hosts** it serves (server
name + aliases, docroot, TLS mode + cert reference, reverse-proxy target, ``mod_remoteip`` trusted
proxies, per-vhost HSTS), and the **PHP-FPM pools** feeding them (process-manager mode, worker
sizing, memory limit, fleet tier). It is what a ``tofu-apache`` / ``tofu-nginx`` provider reads to
realize a web server; it does **not** own the application on top — apps (e.g. WordPress) own their
own config surface and reference a :class:`VirtualHost` / :class:`PHPFPMPool` here.

**It composes ``netbox-services``, it does not re-model it (the netbox-ai pattern):** a running web
server is (optionally) a :class:`netbox_services.ServiceInstance`; ``WebServer`` FKs it, so
``required_plugins = ["netbox_services"]`` and the migration depends on
``netbox_services.0001_initial``.

**Secret policy (load-bearing):** a TLS private key is **never** a field here.
``VirtualHost.cert_ref`` is an OpenBao / PKI **path reference** (the ``netbox-services``
``credential_ref`` convention) — the key material stays in OpenBao.
"""

from netbox.plugins import PluginConfig

__version__ = "0.0.1"


class NetBoxWebServerConfig(PluginConfig):
    name = "netbox_webserver"
    verbose_name = "NetBox Web Server"
    description = "Native SoT for web-server host config (Apache/nginx instances, virtual hosts, PHP-FPM pools)"
    version = __version__
    author = "Jameson"
    base_url = "webserver"
    min_version = "4.6.0"
    max_version = "4.6.99"
    # WebServer.service_instance FKs netbox_services.ServiceInstance and the migration depends on
    # netbox_services.0001_initial, so the dependency is hard and fails fast at startup.
    required_plugins = ["netbox_services"]


config = NetBoxWebServerConfig
