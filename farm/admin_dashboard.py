from django.contrib import admin
from django.template.response import TemplateResponse

from .services import get_dashboard_stats


def _patch_admin_index():
    admin.site.index_template = "admin/farm_index.html"

    original_index = admin.site.index

    def custom_index(request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["farm_stats"] = get_dashboard_stats()
        return original_index(request, extra_context)

    admin.site.index = custom_index


_patch_admin_index()
