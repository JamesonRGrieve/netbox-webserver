# SPDX-License-Identifier: AGPL-3.0-or-later
"""Choice sets for the web-server models. Values match the on-host tokens verbatim (httpd package
family, Apache MPM module, PHP-FPM process-manager mode, TLS termination posture)."""

from utilities.choices import ChoiceSet


class WebServerEngineChoices(ChoiceSet):
    """HTTP engine the server runs. ``apache`` (httpd, MPM + ``mod_php``/``mod_proxy_fcgi``) or
    ``nginx`` (event-driven reverse proxy / ``fastcgi_pass``)."""

    APACHE = "apache"
    NGINX = "nginx"
    CHOICES = [
        (APACHE, "Apache httpd", "red"),
        (NGINX, "nginx", "green"),
    ]


class MPMChoices(ChoiceSet):
    """Apache Multi-Processing Module. ``event`` is the modern default; ``worker`` is threaded;
    ``prefork`` is the process-per-request model ``mod_php`` forces. Ignored for nginx."""

    PREFORK = "prefork"
    WORKER = "worker"
    EVENT = "event"
    CHOICES = [
        (PREFORK, "prefork", "orange"),
        (WORKER, "worker", "blue"),
        (EVENT, "event", "green"),
    ]


class FPMPmChoices(ChoiceSet):
    """PHP-FPM process-manager mode for a pool. ``dynamic`` scales between spare bounds;
    ``static`` fixes ``max_children``; ``ondemand`` forks only under load."""

    STATIC = "static"
    DYNAMIC = "dynamic"
    ONDEMAND = "ondemand"
    CHOICES = [
        (STATIC, "static", "blue"),
        (DYNAMIC, "dynamic", "green"),
        (ONDEMAND, "ondemand", "gray"),
    ]


class SSLModeChoices(ChoiceSet):
    """TLS posture for a virtual host. ``off`` = plain HTTP; ``terminate`` = TLS ends at this
    server (cert from ``cert_ref``); ``passthrough`` = SNI/TCP passthrough to a backend."""

    OFF = "off"
    TERMINATE = "terminate"
    PASSTHROUGH = "passthrough"
    CHOICES = [
        (OFF, "Off (HTTP)", "gray"),
        (TERMINATE, "Terminate", "green"),
        (PASSTHROUGH, "Passthrough", "blue"),
    ]
