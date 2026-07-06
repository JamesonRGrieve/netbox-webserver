# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.routers import NetBoxRouter
from . import views

app_name = "netbox_webserver"

router = NetBoxRouter()
router.register("servers", views.WebServerViewSet)
router.register("virtual-hosts", views.VirtualHostViewSet)
router.register("fpm-pools", views.PHPFPMPoolViewSet)

urlpatterns = router.urls
