from django import template
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

from tapir.core.models import SidebarLinkGroup

register = template.Library()


@register.inclusion_tag("core/sidebar_links.html", takes_context=True)
def farming_sidebar_links(context):
    groups = get_farming_sidebar_link_groups(context["request"])

    for group in groups:
        for link in group.links:
            link["is_active"] = link["url"] == context["request"].path

    context["sidebar_link_groups"] = groups
    return context


def get_farming_sidebar_link_groups(request) -> list[SidebarLinkGroup]:
    overview_group = SidebarLinkGroup(name=_("Übersicht"))
    overview_group.add_link(
        display_name=_("Cockpit"),
        material_icon="dashboard",
        url=reverse_lazy("farming:cockpit"),
    )
    return [overview_group]
