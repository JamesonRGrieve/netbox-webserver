# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks): creation, str, clean() host-XOR rule, constraints,
cascades, and the ArrayField defaults."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.utils import IntegrityError
from django.test import TestCase
from utilities.testing import create_test_device, create_test_virtualmachine
from netbox_webserver.choices import FPMPmChoices, MPMChoices, SSLModeChoices, WebServerEngineChoices
from netbox_webserver.models import PHPFPMPool, VirtualHost, WebServer


def make_server(name, engine=WebServerEngineChoices.APACHE, version="2.4"):
    return WebServer.objects.create(
        name=name,
        engine=engine,
        version=version,
        device=create_test_device(f"host-{name}"),
    )


class WebServerModelTest(TestCase):
    def test_create_str_url_defaults_and_colors(self):
        s = make_server("web1")
        self.assertEqual(str(s), "web1 (apache)")
        self.assertIn("/plugins/webserver/servers/", s.get_absolute_url())
        self.assertEqual(s.get_engine_color(), "red")
        self.assertEqual(s.mpm, MPMChoices.EVENT)
        self.assertEqual(s.get_mpm_color(), "green")
        self.assertEqual(s.default_docroot, "/var/www/html")
        self.assertEqual(s.listen_ports, [80])  # ArrayField callable default
        self.assertEqual(s.host, s.device)

    def test_listen_ports_default_not_shared(self):
        a = make_server("wa")
        b = make_server("wb")
        a.listen_ports.append(443)
        self.assertEqual(b.listen_ports, [80])  # no shared mutable default

    def test_name_unique(self):
        make_server("dup")
        with self.assertRaises(IntegrityError), transaction.atomic():
            WebServer.objects.create(
                name="dup",
                engine=WebServerEngineChoices.NGINX,
                device=create_test_device("host-dup2"),
            )

    def test_clean_requires_exactly_one_host_none(self):
        s = WebServer(name="nohost", engine=WebServerEngineChoices.APACHE)
        with self.assertRaises(ValidationError):
            s.clean()

    def test_clean_rejects_both_hosts(self):
        s = WebServer(
            name="bothhost",
            engine=WebServerEngineChoices.APACHE,
            device=create_test_device("host-both"),
            virtual_machine=create_test_virtualmachine("vm-both"),
        )
        with self.assertRaises(ValidationError):
            s.clean()

    def test_clean_accepts_vm_only(self):
        s = WebServer(
            name="vmonly",
            engine=WebServerEngineChoices.NGINX,
            virtual_machine=create_test_virtualmachine("vm-only"),
        )
        s.clean()  # no raise
        s.save()
        self.assertEqual(s.host, s.virtual_machine)


class VirtualHostModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.server = make_server("vhserver")

    def test_create_str_url_defaults(self):
        v = VirtualHost.objects.create(server=self.server, server_name="example.com", docroot="/srv/web")
        self.assertEqual(str(v), "example.com:80")
        self.assertEqual(v.port, 80)
        self.assertEqual(v.ssl_mode, SSLModeChoices.TERMINATE)
        self.assertEqual(v.get_ssl_mode_color(), "green")
        self.assertEqual(v.aliases, [])  # ArrayField default=list
        self.assertFalse(v.enable_hsts)
        self.assertIn("/plugins/webserver/virtual-hosts/", v.get_absolute_url())

    def test_hardening_fields_persist(self):
        v = VirtualHost.objects.create(
            server=self.server,
            server_name="wp.example.com",
            docroot="/var/www/html",
            port=443,
            ssl_mode=SSLModeChoices.TERMINATE,
            cert_ref="pki/wp.example.com",
            trusted_proxies="10.0.0.1/32",
            enable_hsts=True,
            aliases=["www.wp.example.com"],
        )
        v.refresh_from_db()
        self.assertEqual(v.cert_ref, "pki/wp.example.com")  # a path, not key material
        self.assertEqual(v.trusted_proxies, "10.0.0.1/32")
        self.assertTrue(v.enable_hsts)
        self.assertEqual(v.aliases, ["www.wp.example.com"])

    def test_unique_server_name_port(self):
        VirtualHost.objects.create(server=self.server, server_name="dup.com", docroot="/a", port=80)
        with self.assertRaises(IntegrityError), transaction.atomic():
            VirtualHost.objects.create(server=self.server, server_name="dup.com", docroot="/b", port=80)

    def test_same_name_different_port_allowed(self):
        VirtualHost.objects.create(server=self.server, server_name="ports.com", docroot="/a", port=80)
        VirtualHost.objects.create(server=self.server, server_name="ports.com", docroot="/a", port=443)
        self.assertEqual(VirtualHost.objects.filter(server_name="ports.com").count(), 2)

    def test_cascade_on_server_delete(self):
        s = make_server("vhcascade")
        VirtualHost.objects.create(server=s, server_name="c.com", docroot="/a")
        PHPFPMPool.objects.create(server=s, name="www")
        s.delete()
        self.assertEqual(VirtualHost.objects.filter(server_name="c.com").count(), 0)
        self.assertEqual(PHPFPMPool.objects.filter(name="www", server=s.pk).count(), 0)


class PHPFPMPoolModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.server = make_server("fpmserver")

    def test_create_str_url_defaults(self):
        p = PHPFPMPool.objects.create(server=self.server, name="www")
        self.assertEqual(str(p), "fpmserver: www")
        self.assertEqual(p.pm, FPMPmChoices.DYNAMIC)
        self.assertEqual(p.get_pm_color(), "green")
        self.assertEqual(p.max_children, 16)
        self.assertEqual(p.memory_limit, "256M")
        self.assertIsNone(p.start_servers)  # NULL = pool default
        self.assertIn("/plugins/webserver/fpm-pools/", p.get_absolute_url())

    def test_unique_server_name(self):
        PHPFPMPool.objects.create(server=self.server, name="dup")
        with self.assertRaises(IntegrityError), transaction.atomic():
            PHPFPMPool.objects.create(server=self.server, name="dup")

    def test_same_name_different_server_allowed(self):
        PHPFPMPool.objects.create(server=self.server, name="shared")
        other = make_server("fpmserver2")
        PHPFPMPool.objects.create(server=other, name="shared")
        self.assertEqual(PHPFPMPool.objects.filter(name="shared").count(), 2)
