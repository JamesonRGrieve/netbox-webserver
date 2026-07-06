<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# netbox-webserver — Design

## 0. Purpose

NetBox is the native source of truth for **web-server host configuration** — the data a
`tofu-apache` / `tofu-nginx` provider reads to stand up and reconcile a real Apache httpd or nginx
server: which engine at which version, its global tuning, the virtual hosts it serves, and the
PHP-FPM pools that back them. The application on top (WordPress, a static site, an app behind a
reverse proxy) is explicitly **not** modeled: apps own their own config surface and merely
*reference* a `VirtualHost` / `PHPFPMPool` here. This plugin owns the *web server*, not the *app*.

Everything is a real typed column or a child row — no `config_context`, no CustomField data-blob
(the workspace's retired anti-pattern). The tuned surface maps to the managed `httpd.conf` /
`<VirtualHost>` / `pool.d/*.conf` the ansible web-server playbooks emit, so a reconciler reads each
knob back losslessly.

## 1. Model diagram

```
              netbox_services.ServiceInstance   dcim.Device   virtualization.VirtualMachine
                           ▲ (opt FK)               ▲ (XOR host FK) ▲
                           │                         │              │
                    ┌──────┴─────────────────────────┴──────────────┴──┐
                    │                    WebServer                      │
                    │  name·engine·version·mpm·server_admin·            │
                    │  default_docroot·listen_ports[]                   │
                    └───────────────┬─────────────────────┬────────────┘
                       FK vhosts    │                     │ FK fpm_pools
                                    ▼                     ▼
                              VirtualHost             PHPFPMPool
                     server_name·aliases[]·docroot·   name·pm·max_children·
                     port·ssl_mode·cert_ref·          start_servers·min/max_spare·
                     proxy_pass·trusted_proxies·      memory_limit·profile
                     enable_hsts·custom_directives
```

- **WebServer** is the anchor. Host is exactly one of `dcim.Device` (raw-OS install) or
  `virtualization.VirtualMachine` (the common CT/VM case) — enforced by `clean()` (`bool(device)
  != bool(vm)`). `service_instance` is an *optional* composition link to the netbox-services
  instance that deployed it (`on_delete=SET_NULL` — deleting the instance record must not cascade
  away the server SoT). `listen_ports` is an `ArrayField` with a **callable** default (`[80]`) so
  no mutable list is shared across instances; `mpm` applies only to Apache.
- **VirtualHost** (FK server, CASCADE) is one `<VirtualHost>` / nginx `server {}`. `ssl_mode`
  selects the TLS posture (off / terminate / passthrough); the `(server, server_name, port)` tuple
  is unique so the same name can serve `:80` and `:443` distinctly.
- **PHPFPMPool** (FK server, CASCADE) is one `[pool]`. The sizing fields are nullable → NULL = let
  the pool/engine default apply, a value = explicit override (the netbox-zfs settable-field
  precedent), tuned per `pm` (`dynamic` uses the spare bounds; `static` fixes `max_children`;
  `ondemand` forks on demand).

## 2. The compose-with-netbox-services boundary

`netbox-services` already owns the service catalog + instance layer. A deployed web server *is* a
`ServiceInstance`; `WebServer` **FKs** that instance rather than re-modeling deployment metadata.
`required_plugins = ["netbox_services"]` + the migration dependency on `netbox_services.0001_initial`
make the dependency hard and fail-fast — the `netbox-ai` pattern. This plugin adds only the
*web-server-native* config surface `ServiceInstance` cannot express.

## 3. The WordPress → web-server relationship

`netbox_wordpress.WordPressSite` today carries knobs that are properly **web-server** concerns:

| WordPressSite field | Web-server home here |
|---|---|
| `trusted_proxies` (mod_remoteip CIDRs) | `VirtualHost.trusted_proxies` |
| `enable_hsts` | `VirtualHost.enable_hsts` |
| `install_path` (Apache DocumentRoot) | `VirtualHost.docroot` / `WebServer.default_docroot` |
| `fpm_profile` (low/medium/high tier) | `PHPFPMPool.profile` (+ the concrete `pm`/sizing) |

These are modeled natively here so a **future** integration can add a `WordPressSite` →
`VirtualHost` / `PHPFPMPool` link and read the hardening/FPM surface from this layer instead of the
app layer. That integration is out of scope for this baseline, and **this plugin does not modify
netbox-wordpress** — the WordPress fields stay put until the link is introduced and a migration
moves ownership. This scaffold only establishes the correct home for the surface.

## 4. Secret-ref policy

A TLS private key (or any secret) is **never** a model field. `VirtualHost.cert_ref` is an **OpenBao
/ PKI path reference** — the `netbox-services` `credential_ref` convention. NetBox holds the
structure (which vhost terminates TLS with which cert, which proxies are trusted); OpenBao / the PKI
holds the key material, resolved at apply time by the provider. State and change logs never carry a
plaintext key.

## 5. Consumer note (how the providers read this)

- **`tofu-apache` / `tofu-nginx` (in-house providers)** read `WebServer` + its `VirtualHost` /
  `PHPFPMPool` rows as the SoT for **install + global config + vhosts + FPM**: install the engine at
  `version`, render the managed config from the typed fields (nullable pool knobs → omit → default),
  wire each vhost's TLS from `ssl_mode` + `cert_ref` (fetching the cert from OpenBao / PKI at that
  path, never from NetBox), and emit the `mod_remoteip`/HSTS directives from `trusted_proxies` /
  `enable_hsts`.

## 6. Verification owed (cannot run offline — no NetBox env in the build host)

The full NetBox Django test run and `makemigrations netbox_webserver --check --dry-run` require a
live NetBox and are **owed**, not yet run here. `python -m py_compile` passes on every module.
Re-confirm against the pinned NetBox 4.6:

- the `WebServer` FK targets serialize (`dcim.device`, `virtualization.virtualmachine`,
  `netbox_services.serviceinstance`) and the migration `dependencies` resolve;
- the `ArrayField` defaults deconstruct to the same paths (`netbox_webserver.models.default_listen_ports`
  and builtin `list`) so `--check` reports no changes;
- the `ServiceInstanceSerializer` import path (`netbox_services.api.serializers`) is stable;
- run `python /opt/netbox/app/netbox/manage.py test netbox_webserver --keepdb -v2` green.

Open deep-work items are tracked in `todo.json` (live migration verification, wheel deploy +
backfill, the `WordPressSite` → `VirtualHost`/`PHPFPMPool` integration + ownership migration, and
the seeder).
