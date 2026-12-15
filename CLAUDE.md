# netbox-webserver — Agent Operating Guide

Adapted from the sibling `../netbox-database` plugin (same engineering + test discipline),
re-targeted to the **web-server host layer**.

`netbox-webserver` is an **AGPL-3.0** NetBox 4.6 plugin: the **native source of truth for
web-server host config** — which HTTP engine (Apache httpd / nginx) at which version runs where, its
global tuning (MPM, default docroot, listen ports, ServerAdmin), the **virtual hosts** it serves
(server name + aliases, docroot, TLS mode + `cert_ref`, reverse-proxy target, `mod_remoteip`
trusted proxies, per-vhost HSTS, escape-hatch directives), and the **PHP-FPM pools** feeding them
(process-manager mode, worker sizing, memory limit, fleet tier). It is what a `tofu-apache` /
`tofu-nginx` provider reads. It does **not** own the application on top — apps own their config and
reference a `VirtualHost` / `PHPFPMPool` here. See **DESIGN.md** for the full data model, the
compose boundary, the WordPress relationship, and verification owed.

**It composes `netbox-services`, it does not re-model it (the netbox-ai pattern):** a running web
server is (optionally) a `netbox_services.ServiceInstance` — `WebServer` **FKs** it, so
`required_plugins = ["netbox_services"]` and the migration depends on `netbox_services.0001_initial`.

**This unblocks the WordPress hardening/FPM surface.** The knobs on
`netbox_wordpress.WordPressSite` (`trusted_proxies`, `enable_hsts`, `install_path`, `fpm_profile`)
are web-server concerns; they are modeled natively here (on `VirtualHost` / `PHPFPMPool`) so a
future integration can link `WordPressSite` → `VirtualHost` / `PHPFPMPool`. **Do NOT modify
netbox-wordpress** — the link + ownership migration is a later, tracked item.

**Secret policy (load-bearing):** a TLS private key is **never** a field here.
`VirtualHost.cert_ref` is an **OpenBao / PKI path** reference (the netbox-services convention).
NetBox holds the structure; OpenBao / the PKI holds the key.

---

## Key Directives / Rules

### DO, ALWAYS:
- If functionality won't work without a parameter, make it a **required positional** parameter.
- Any time you modify a source file, ensure its accompanying test under `netbox_webserver/tests/`
  contains **comprehensive tests for the change WITHOUT MOCKS**, so `manage.py test
  netbox_webserver` discovers them, and update any `.md` in the same directory that references it.
- Write concise code (avoid obvious comments; one-liners where possible).
- Model tuned config as **nullable typed fields** (FPM sizing) — NULL = default, a value =
  explicit override (the netbox-zfs settable-field precedent). Never a JSON blob.
- Use a **callable** default for `ArrayField` (`default_listen_ports`, builtin `list`) — never a
  shared mutable list literal.
- **SPDX header on every source file**: `# SPDX-License-Identifier: AGPL-3.0-or-later`.

### DO NOT, EVER, UNDER ANY CIRCUMSTANCE:
- Make assumptions, or answer with "is likely", "probably", or "might be".
- Store a TLS private key (or any secret value) in a model field. Only OpenBao / PKI path refs.
- Model the running-service deployment metadata or HA — that is `netbox_services.ServiceInstance` /
  `netbox_services.HAMirror`. Compose by FK; never duplicate.
- Modify `netbox-wordpress` from here. The `WordPressSite` → `VirtualHost`/`PHPFPMPool` link is a
  separate tracked change with its own ownership migration.
- Re-introduce a `config_context` blob or a CustomField/JSONField used as a data-blob.
- Use frame-local or thread-local state instead of passing data via parameters.
- Skip a failing test; keep a broken path as a fallback; or re-implement a function in a second
  location to bypass the original. No bandaid fixes.
- **Mock the database, the ORM, the NetBox API test client, or any integration path.** Tests run
  against a **real test database** with real `WebServer` / core `dcim.Device` /
  `virtualization.VirtualMachine` / `netbox_services.ServiceInstance` rows.

### Python / Django Guidelines:
- Import children of `datetime`: `from datetime import date` — never `import datetime`.
- Package-relative imports inside `netbox_webserver` (`from .models import WebServer`); core/sibling
  use the real path (`from dcim.models import Device`,
  `from netbox_services.api.serializers import ServiceInstanceSerializer`).
- FKs to core/sibling models in `models.py` use **string labels** (`"dcim.Device"`,
  `"virtualization.VirtualMachine"`, `"netbox_services.ServiceInstance"`) — never import them there.
- Models inherit `netbox.models.NetBoxModel` (custom fields, tags, journaling, GraphQL — free).

---

## Architecture (NetBox 4.6 plugin)

| File | Responsibility |
|------|----------------|
| `__init__.py` | `PluginConfig` — name `netbox_webserver`, `base_url='webserver'`, min/max 4.6, `required_plugins=["netbox_services"]` |
| `choices.py` | `ChoiceSet`s: `WebServerEngineChoices`, `MPMChoices`, `FPMPmChoices`, `SSLModeChoices` |
| `models.py` | the 3 models below (with `WebServer.clean()` host-XOR rule) + `default_listen_ports` |
| `migrations/0001_initial.py` | hand-authored (NetBox disables makemigrations in prod); verify with `makemigrations --check --dry-run`; deps: dcim, extras, virtualization, netbox_services |
| `api/serializers.py`, `api/views.py`, `api/urls.py` | REST (`NetBoxModelViewSet`, `NetBoxRouter`) — the contract the providers + seeder read; nests dcim/virtualization/netbox_services serializers |
| `filtersets.py` | `NetBoxModelFilterSet` per model (explicit `<fk>_id` + `search()`) |
| `tables.py`, `forms.py`, `navigation.py`, `views.py`, `urls.py` | UI (generic NetBox views; `_routes()` helper; PluginMenu groups Servers / Virtual Hosts / FPM Pools) |
| `graphql/__init__.py` | placeholder (auto GraphQL via `NetBoxModel`) |

### Model — web server + vhosts + FPM pools
- **WebServer**: `name`·`engine`·`version`·`mpm`·`server_admin`·`default_docroot`·`listen_ports`;
  host is exactly one of `device`("dcim.Device") XOR `virtual_machine`("virtualization.VirtualMachine")
  (`clean()`); optional `service_instance`("netbox_services.ServiceInstance", SET_NULL).
  - **VirtualHost** (FK server): `server_name`·`aliases`·`docroot`·`port`·`ssl_mode`·`cert_ref`
    (OpenBao/PKI path)·`proxy_pass`·`trusted_proxies`·`enable_hsts`·`custom_directives`; unique
    `(server, server_name, port)`.
  - **PHPFPMPool** (FK server): `name`·`pm`·`max_children`·nullable `start_servers`/`min_spare`/
    `max_spare`·`memory_limit`·`profile`; unique `(server, name)`.

---

## Testing (NO MOCKS — real DB, NetBox test framework)

- Tests live in `netbox_webserver/tests/` (`test_models.py`, `test_api.py`, `test_filtersets.py`).
  Build real servers via a `make_server`/`_server` helper over `create_test_device` /
  `create_test_virtualmachine`. WebServer host-binds per row (device XOR VM); the vhost/pool rows
  FK a server (not 1:1) so they may share one.
- `test_models` covers `clean()` (host XOR) + every uniqueness constraint + cascade + the ArrayField
  callable default (not shared); `test_api` runs the CRUD mixins per model; `test_filtersets`
  covers FK-id scoping, choice filters, and `search()`.
- **Run**: `python /opt/netbox/app/netbox/manage.py test netbox_webserver --keepdb -v2`.
- **Verification owed (cannot run offline — no NetBox env in the build host):**
  `makemigrations netbox_webserver --check --dry-run` on an ephemeral NetBox, and a full test run.
  Re-confirm against the pinned NetBox 4.6: the FK-target serialization (`dcim.device`,
  `virtualization.virtualmachine`, `netbox_services.serviceinstance`), the migration `dependencies`,
  the `ArrayField` default deconstruction, and the
  `netbox_services.api.serializers.ServiceInstanceSerializer` import path. `py_compile` passes on
  every module today.
- **Never skip a failing test** — fix the root cause.

---

## Licensing
- **AGPL-3.0-or-later**, SPDX header in every file (SOP → *Code Quality and Testing*).

## Gate and ratchets

Never run lint, type checks or tests on the desktop. The gate runs on a build runner under a Chief of Staff GO, on an
ephemeral NetBox at prod's release with every SI 186 plugin loaded (SOP *Testing a NetBox Plugin on a Build Runner*),
in two tiers; the slow tier runs only once the fast tier is green at that SHA.

- **Fast:** `tools/test_ratchet.py`, `ruff format --check` (zero diff, hard), then the measured metrics: `ruff check`,
  `basedpyright --strict` (app and tests counted apart), `--verifytypes` (needs `netbox_webserver/py.typed`), `vulture
  --min-confidence 80` and `tools/ratchet.py scan`; then `tools/ratchet.py check fast`.
- **Slow:** `makemigrations netbox_webserver --check --dry-run`, the suite under coverage (`[tool.coverage]` in
  `pyproject.toml`), then `tools/ratchet.py check slow` and `final`.

`.ratchet-baseline.json` holds every metric; a metric may improve and never regress. The gate never writes the
baseline: a seed or an improvement fails the run with the whole baseline printed between `RATCHET_BASELINE_BEGIN` and
`RATCHET_BASELINE_END`, and that block is committed as the new baseline. `tools/ratchet.py` and `tools/test_ratchet.py`
are byte-identical copies of netbox-host's reference (checked by md5); change them there first.
