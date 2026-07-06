# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.plugins import PluginMenu, PluginMenuButton, PluginMenuItem


def _item(model, label):
    return PluginMenuItem(
        link=f"plugins:netbox_webserver:{model}_list",
        link_text=label,
        buttons=[
            PluginMenuButton(f"plugins:netbox_webserver:{model}_add", "Add", "mdi mdi-plus-thick")
        ],
    )


menu = PluginMenu(
    label="Web Server",
    groups=(
        ("Servers", (_item("webserver", "Web Servers"),)),
        ("Virtual Hosts", (_item("virtualhost", "Virtual Hosts"),)),
        ("FPM Pools", (_item("phpfpmpool", "PHP-FPM Pools"),)),
    ),
    icon_class="mdi mdi-web",
)
