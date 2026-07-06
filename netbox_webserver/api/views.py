# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.viewsets import NetBoxModelViewSet
from .. import filtersets
from ..models import PHPFPMPool, VirtualHost, WebServer
from .serializers import PHPFPMPoolSerializer, VirtualHostSerializer, WebServerSerializer


class WebServerViewSet(NetBoxModelViewSet):
    queryset = WebServer.objects.prefetch_related("device", "virtual_machine", "service_instance", "tags")
    serializer_class = WebServerSerializer
    filterset_class = filtersets.WebServerFilterSet


class VirtualHostViewSet(NetBoxModelViewSet):
    queryset = VirtualHost.objects.prefetch_related("server", "tags")
    serializer_class = VirtualHostSerializer
    filterset_class = filtersets.VirtualHostFilterSet


class PHPFPMPoolViewSet(NetBoxModelViewSet):
    queryset = PHPFPMPool.objects.prefetch_related("server", "tags")
    serializer_class = PHPFPMPoolSerializer
    filterset_class = filtersets.PHPFPMPoolFilterSet
