from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("export/excel/", views.export_excel_view, name="export_excel"),
]
