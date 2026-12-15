# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks).

WebServer requires exactly one host (device XOR VM), so each create row supplies a device pk. The
VirtualHost / PHPFPMPool rows FK a server (not 1:1), so they may share a server."""

import unittest

from utilities.testing import APIViewTestCases, create_test_device
from netbox_webserver.choices import WebServerEngineChoices
from netbox_webserver.models import PHPFPMPool, VirtualHost, WebServer


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    # Plugin API views register under the `plugins-api:<app_label>-api` namespace;
    # without this override the test base reverses `<app_label>-api:…` (no
    # `plugins-api` prefix) → NoReverseMatch. See utilities/testing/api.py.
    view_namespace = "plugins-api:netbox_webserver"

    @classmethod
    def setUpClass(cls):
        if cls is _CRUD:
            raise unittest.SkipTest("abstract API test base")
        super().setUpClass()


def _server(name, engine=WebServerEngineChoices.APACHE, version="2.4"):
    return WebServer.objects.create(name=name, engine=engine, version=version, device=create_test_device(f"h-{name}"))


class WebServerAPITest(_CRUD):
    model = WebServer
    brief_fields = ["display", "engine", "id", "name", "url", "version"]
    bulk_update_data = {"default_docroot": "/srv/www"}

    @classmethod
    def setUpTestData(cls):
        for i in range(3):
            _server(f"exist-{i}")
        devs = [create_test_device(f"new-{i}") for i in range(3)]
        cls.create_data = [
            {"name": "srv-a", "engine": "apache", "version": "2.4", "device": devs[0].pk, "mpm": "prefork"},
            {"name": "srv-b", "engine": "nginx", "version": "1.26", "device": devs[1].pk, "listen_ports": [80, 443]},
            {"name": "srv-c", "engine": "apache", "device": devs[2].pk, "server_admin": "ops@example.com"},
        ]


class VirtualHostAPITest(_CRUD):
    model = VirtualHost
    brief_fields = ["display", "id", "port", "server", "server_name", "url"]
    bulk_update_data = {"enable_hsts": True}

    @classmethod
    def setUpTestData(cls):
        srv = _server("vh-host")
        VirtualHost.objects.bulk_create(
            [
                VirtualHost(server=srv, server_name="a.com", docroot="/a", port=80),
                VirtualHost(server=srv, server_name="b.com", docroot="/b", port=80),
                VirtualHost(server=srv, server_name="c.com", docroot="/c", port=80),
            ]
        )
        cls.create_data = [
            {
                "server": srv.pk,
                "server_name": "k1.com",
                "docroot": "/k1",
                "port": 443,
                "ssl_mode": "terminate",
                "cert_ref": "pki/k1",
            },
            {
                "server": srv.pk,
                "server_name": "k2.com",
                "docroot": "/k2",
                "trusted_proxies": "10.0.0.1",
                "enable_hsts": True,
            },
            {
                "server": srv.pk,
                "server_name": "k3.com",
                "docroot": "/k3",
                "aliases": ["www.k3.com"],
                "proxy_pass": "http://127.0.0.1:8080",
            },
        ]


class PHPFPMPoolAPITest(_CRUD):
    model = PHPFPMPool
    brief_fields = ["display", "id", "name", "pm", "server", "url"]
    bulk_update_data = {"memory_limit": "512M"}

    @classmethod
    def setUpTestData(cls):
        srv = _server("fpm-host")
        PHPFPMPool.objects.bulk_create(
            [
                PHPFPMPool(server=srv, name="p1"),
                PHPFPMPool(server=srv, name="p2", pm="static"),
                PHPFPMPool(server=srv, name="p3", pm="ondemand"),
            ]
        )
        cls.create_data = [
            {
                "server": srv.pk,
                "name": "k1",
                "pm": "dynamic",
                "max_children": 32,
                "start_servers": 4,
                "min_spare": 2,
                "max_spare": 8,
            },
            {"server": srv.pk, "name": "k2", "pm": "static", "max_children": 8, "memory_limit": "128M"},
            {"server": srv.pk, "name": "k3", "pm": "ondemand", "profile": "low"},
        ]
