# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSet tests against a real DB (no mocks): FK-id scoping, choice filters, and search()."""

from django.test import TestCase
from utilities.testing import create_test_device
from netbox_webserver.choices import FPMPmChoices, SSLModeChoices, WebServerEngineChoices
from netbox_webserver.filtersets import PHPFPMPoolFilterSet, VirtualHostFilterSet, WebServerFilterSet
from netbox_webserver.models import PHPFPMPool, VirtualHost, WebServer


def _server(name, engine=WebServerEngineChoices.APACHE, version="2.4"):
    return WebServer.objects.create(name=name, engine=engine, version=version, device=create_test_device(f"h-{name}"))


class WebServerFilterSetTest(TestCase):
    queryset = WebServer.objects.all()

    @classmethod
    def setUpTestData(cls):
        cls.s1 = _server("apache1", WebServerEngineChoices.APACHE)
        cls.s2 = _server("nginx1", WebServerEngineChoices.NGINX)

    def test_engine(self):
        self.assertEqual(WebServerFilterSet({"engine": ["nginx"]}, self.queryset).qs.count(), 1)

    def test_device_id_scopes(self):
        self.assertEqual(WebServerFilterSet({"device_id": [self.s1.device_id]}, self.queryset).qs.count(), 1)

    def test_search(self):
        self.assertEqual(WebServerFilterSet({"q": "nginx1"}, self.queryset).qs.count(), 1)


class VirtualHostFilterSetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.s1 = _server("vf1")
        cls.s2 = _server("vf2")
        VirtualHost.objects.bulk_create(
            [
                VirtualHost(server=cls.s1, server_name="alpha.com", docroot="/a", ssl_mode=SSLModeChoices.TERMINATE),
                VirtualHost(server=cls.s1, server_name="beta.com", docroot="/b", ssl_mode=SSLModeChoices.OFF),
                VirtualHost(server=cls.s2, server_name="gamma.com", docroot="/g", ssl_mode=SSLModeChoices.PASSTHROUGH),
            ]
        )

    def test_server_scope(self):
        self.assertEqual(VirtualHostFilterSet({"server_id": [self.s1.pk]}, VirtualHost.objects.all()).qs.count(), 2)

    def test_ssl_mode(self):
        self.assertEqual(
            VirtualHostFilterSet({"ssl_mode": [SSLModeChoices.PASSTHROUGH]}, VirtualHost.objects.all()).qs.count(), 1
        )

    def test_search(self):
        self.assertEqual(VirtualHostFilterSet({"q": "gamma.com"}, VirtualHost.objects.all()).qs.count(), 1)


class PHPFPMPoolFilterSetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.s1 = _server("pf1")
        cls.s2 = _server("pf2")
        PHPFPMPool.objects.bulk_create(
            [
                PHPFPMPool(server=cls.s1, name="www", pm=FPMPmChoices.DYNAMIC, profile="high"),
                PHPFPMPool(server=cls.s1, name="admin", pm=FPMPmChoices.STATIC, profile="low"),
                PHPFPMPool(server=cls.s2, name="api", pm=FPMPmChoices.ONDEMAND, profile="medium"),
            ]
        )

    def test_server_scope(self):
        self.assertEqual(PHPFPMPoolFilterSet({"server_id": [self.s1.pk]}, PHPFPMPool.objects.all()).qs.count(), 2)

    def test_pm(self):
        self.assertEqual(PHPFPMPoolFilterSet({"pm": [FPMPmChoices.ONDEMAND]}, PHPFPMPool.objects.all()).qs.count(), 1)

    def test_search(self):
        self.assertEqual(PHPFPMPoolFilterSet({"q": "high"}, PHPFPMPool.objects.all()).qs.count(), 1)
