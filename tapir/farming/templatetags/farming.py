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

    planning_group = SidebarLinkGroup(name=_("Planung"))
    planning_group.add_link(
        display_name=_("Anteilsinhalt & Bedarf"),
        material_icon="shopping_basket",
        url=reverse_lazy("farming:demand"),
    )
    # STUB BEGIN [M2] Planting plan and seeds pages
    planning_group.add_link(
        display_name=_("Anbauplan"),
        material_icon="view_timeline",
        url=reverse_lazy("farming:planting-plan"),
    )
    planning_group.add_link(
        display_name=_("Saatgut"),
        material_icon="grain",
        url=reverse_lazy("farming:seeds"),
    )
    # STUB END [M2]

    # STUB BEGIN [M3] Field plan and visualisation pages
    fields_group = SidebarLinkGroup(name=_("Flächen"))
    fields_group.add_link(
        display_name=_("Flächenplan"),
        material_icon="grid_view",
        url=reverse_lazy("farming:field-plan"),
    )
    fields_group.add_link(
        display_name=_("Visualisierung"),
        material_icon="draw",
        url=reverse_lazy("farming:visualisation"),
    )
    # STUB END [M3]

    # STUB BEGIN [M4-M5] Tasks, mobile field view and harvest pages
    field_work_group = SidebarLinkGroup(name=_("Feld"))
    field_work_group.add_link(
        display_name=_("Aufgaben"),
        material_icon="task_alt",
        url=reverse_lazy("farming:tasks"),
    )
    field_work_group.add_link(
        display_name=_("Feld (mobil)"),
        material_icon="smartphone",
        url=reverse_lazy("farming:field"),
    )
    field_work_group.add_link(
        display_name=_("Ernte"),
        material_icon="scale",
        url=reverse_lazy("farming:harvest"),
    )
    # STUB END [M4-M5]

    master_data_group = SidebarLinkGroup(name=_("Stammdaten"))
    master_data_group.add_link(
        display_name=_("Kulturen & Familien"),
        material_icon="eco",
        url=reverse_lazy("farming:master-data"),
    )

    return [
        overview_group,
        planning_group,
        fields_group,
        field_work_group,
        master_data_group,
    ]
