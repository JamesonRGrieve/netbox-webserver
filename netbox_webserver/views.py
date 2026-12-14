# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.views import generic
from . import filtersets, forms, models, tables
from .detail import GenericDetailView


class WebServerView(GenericDetailView):
    queryset = models.WebServer.objects.all()


class WebServerListView(generic.ObjectListView):
    queryset = models.WebServer.objects.all()
    table = tables.WebServerTable
    filterset = filtersets.WebServerFilterSet
    filterset_form = forms.WebServerFilterForm


class WebServerEditView(generic.ObjectEditView):
    queryset = models.WebServer.objects.all()
    form = forms.WebServerForm


class WebServerDeleteView(generic.ObjectDeleteView):
    queryset = models.WebServer.objects.all()


class WebServerBulkDeleteView(generic.BulkDeleteView):
    queryset = models.WebServer.objects.all()
    table = tables.WebServerTable


class VirtualHostView(GenericDetailView):
    queryset = models.VirtualHost.objects.all()


class VirtualHostListView(generic.ObjectListView):
    queryset = models.VirtualHost.objects.all()
    table = tables.VirtualHostTable
    filterset = filtersets.VirtualHostFilterSet
    filterset_form = forms.VirtualHostFilterForm


class VirtualHostEditView(generic.ObjectEditView):
    queryset = models.VirtualHost.objects.all()
    form = forms.VirtualHostForm


class VirtualHostDeleteView(generic.ObjectDeleteView):
    queryset = models.VirtualHost.objects.all()


class VirtualHostBulkDeleteView(generic.BulkDeleteView):
    queryset = models.VirtualHost.objects.all()
    table = tables.VirtualHostTable


class PHPFPMPoolView(GenericDetailView):
    queryset = models.PHPFPMPool.objects.all()


class PHPFPMPoolListView(generic.ObjectListView):
    queryset = models.PHPFPMPool.objects.all()
    table = tables.PHPFPMPoolTable
    filterset = filtersets.PHPFPMPoolFilterSet
    filterset_form = forms.PHPFPMPoolFilterForm


class PHPFPMPoolEditView(generic.ObjectEditView):
    queryset = models.PHPFPMPool.objects.all()
    form = forms.PHPFPMPoolForm


class PHPFPMPoolDeleteView(generic.ObjectDeleteView):
    queryset = models.PHPFPMPool.objects.all()


class PHPFPMPoolBulkDeleteView(generic.BulkDeleteView):
    queryset = models.PHPFPMPool.objects.all()
    table = tables.PHPFPMPoolTable
