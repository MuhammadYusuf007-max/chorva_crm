import json

from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse

from .excel_io import export_workbook, import_workbook
from .services import get_dashboard_stats


def dashboard_view(request):
    stats = get_dashboard_stats()
    stats["chart_labels_json"] = json.dumps(stats["chart_labels"])
    stats["chart_values_json"] = json.dumps(stats["chart_values"])
    return render(request, "dashboard.html", stats)


@staff_member_required
def export_excel_view(request):
    buffer = export_workbook()
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="chorva_export.xlsx"'
    return response
