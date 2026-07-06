<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# netbox-webserver

A NetBox 4.6 plugin: the **native source of truth for web-server host config** — which HTTP engine
(Apache httpd / nginx) at which version runs on which host, its global tuning (Apache MPM, default
docroot, listen ports, ServerAdmin), the **virtual hosts** it serves (server name + aliases,
docroot, TLS mode + cert reference, reverse-proxy target, `mod_remoteip` trusted proxies, per-vhost
HSTS), and the **PHP-FPM pools** feeding them (process-manager mode, worker sizing, memory limit,
fleet tier).

It is what a `tofu-apache` / `tofu-nginx` provider reads to realize a web server. It does **not**
own the application on top — apps (e.g. WordPress) own their own config surface and reference a
`VirtualHost` / `PHPFPMPool` here.

## Scope

- **In scope:** the HTTP engine instance, its global tuning, its virtual hosts (TLS posture, proxy,
  hardening headers, `mod_remoteip`), and its PHP-FPM pools.
- **Out of scope:** application config (WordPress etc. own it in `netbox-wordpress`), TLS key
  material (OpenBao / PKI owns it — `cert_ref` is a path), and the running-service deployment
  metadata + HA (that lives in `netbox-services` — reused, never duplicated).

## Composes netbox-services

A running web server is (optionally) a `netbox_services.ServiceInstance`. `WebServer` FKs it, so
`PluginConfig.required_plugins = ["netbox_services"]` and the migration depends on
`netbox_services.0001_initial`. This plugin is the **web-server-native layer on top of**
`ServiceInstance` — it references, it does not re-model (the `netbox-ai` pattern).

## The WordPress-hardening surface lives here

The FPM / hardening knobs that today sit on `netbox_wordpress.WordPressSite` — `trusted_proxies`
and `enable_hsts` (`mod_remoteip`), the docroot (`install_path`), and the `fpm_profile` tier — are
conceptually **web-server** concerns. They are modeled natively here on `VirtualHost` /
`PHPFPMPool` so a future integration can link `WordPressSite` → `VirtualHost` / `PHPFPMPool` and
read them from this layer. This plugin does **not** modify `netbox-wordpress`.

## Model

- **WebServer** — `name`, `engine` (apache/nginx), `version`, `mpm` (Apache MPM), `server_admin`,
  `default_docroot`, `listen_ports` (array); host is exactly one of `device` (raw-OS) or
  `virtual_machine` (enforced in `clean()`); optional `service_instance` composition link.
  - **VirtualHost** (FK server) — `server_name`, `aliases` (array), `docroot`, `port`, `ssl_mode`
    (off/terminate/passthrough), `cert_ref` (**OpenBao / PKI path**), `proxy_pass`,
    `trusted_proxies` (`mod_remoteip`), `enable_hsts`, `custom_directives`. Unique per
    `(server, server_name, port)`.
  - **PHPFPMPool** (FK server) — `name`, `pm` (static/dynamic/ondemand), `max_children`,
    `start_servers`, `min_spare`, `max_spare`, `memory_limit`, `profile` (fleet tier). Unique per
    `(server, name)`.

All models inherit `NetBoxModel` (custom fields, tags, change logging, GraphQL, REST API).

## Secret policy

A TLS private key is **never** a field here. `VirtualHost.cert_ref` is an **OpenBao / PKI path
reference** (the `netbox-services` convention). NetBox holds the structure; OpenBao holds the key.

## Install

```bash
uv pip install --python /opt/netbox/venv/bin/python netbox-webserver   # or: pip install -e .
# add "netbox_webserver" to PLUGINS in configuration.py (netbox_services must be enabled too)
python manage.py migrate netbox_webserver
python manage.py collectstatic --no-input
systemctl restart netbox netbox-rq
```

## Develop / test

Tests run against a **real NetBox test database** (no mocks) via NetBox's Django test framework.

```bash
python /opt/netbox/app/netbox/manage.py test netbox_webserver --keepdb -v2
```

## License

AGPL-3.0-or-later.
