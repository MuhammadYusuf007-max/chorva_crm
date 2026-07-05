from django.contrib import admin, messages
from django.http import HttpResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from import_export.admin import ImportExportModelAdmin

from .excel_io import export_workbook
from .models import (
    Cattle,
    ExtraExpense,
    FeedInventory,
    FeedType,
    MonthlyDistribution,
    MonthlyOverhead,
    Worker,
)
from .resources import (
    CattleResource,
    ExtraExpenseResource,
    FeedInventoryResource,
    FeedTypeResource,
    MonthlyOverheadResource,
    WorkerResource,
)
from .services import distribute_monthly_expenses, get_dashboard_stats
from .utils import format_som as fmt


def currency_display(value):
    return format_html('<span class="chorva-currency">{}</span>', fmt(value))


def empty_cell():
    return mark_safe('<span class="text-muted">&mdash;</span>')


@admin.register(Worker)
class WorkerAdmin(ImportExportModelAdmin):
    resource_class = WorkerResource
    list_display = ("name", "display_base_salary", "display_bonus", "display_food", "display_total")
    search_fields = ("name",)
    list_per_page = 25

    @admin.display(description="Asosiy oylik", ordering="base_salary")
    def display_base_salary(self, obj):
        return currency_display(obj.base_salary)

    @admin.display(description="Bonus/Jarima", ordering="bonus_charge")
    def display_bonus(self, obj):
        return currency_display(obj.bonus_charge)

    @admin.display(description="Oziq-ovqat", ordering="food_allowance")
    def display_food(self, obj):
        return currency_display(obj.food_allowance)

    @admin.display(description="Jami oylik")
    def display_total(self, obj):
        return format_html("<strong class=\"chorva-currency\">{}</strong>", fmt(obj.total_monthly_cost))


@admin.register(FeedType)
class FeedTypeAdmin(ImportExportModelAdmin):
    resource_class = FeedTypeResource
    list_display = ("name", "inventory_count", "total_stock")

    @admin.display(description="Yozuvlar")
    def inventory_count(self, obj):
        return obj.feedinventory_set.count()

    @admin.display(description="Jami qolgan qop")
    def total_stock(self, obj):
        return sum(i.stock_remaining for i in obj.feedinventory_set.all())


@admin.register(FeedInventory)
class FeedInventoryAdmin(ImportExportModelAdmin):
    resource_class = FeedInventoryResource
    list_display = (
        "feed_type", "purchase_date", "quantity_bags",
        "display_price", "stock_remaining", "display_used", "display_spent",
    )
    list_filter = ("feed_type",)
    date_hierarchy = "purchase_date"
    list_per_page = 25

    @admin.display(description="1 qop narxi", ordering="price_per_bag")
    def display_price(self, obj):
        return currency_display(obj.price_per_bag)

    @admin.display(description="Ishlatilgan qop")
    def display_used(self, obj):
        used = obj.used_quantity
        if used > 0:
            return format_html('<span class="badge bg-warning text-dark">{} qop</span>', used)
        return "0"

    @admin.display(description="Sarflangan summa")
    def display_spent(self, obj):
        return currency_display(obj.total_spent_on_used_feed)


@admin.register(ExtraExpense)
class ExtraExpenseAdmin(ImportExportModelAdmin):
    resource_class = ExtraExpenseResource
    list_display = ("name", "date_incurred", "display_price", "distributed_badge")
    list_filter = ("is_distributed", "date_incurred")
    date_hierarchy = "date_incurred"
    search_fields = ("name",)

    @admin.display(description="Summa", ordering="price")
    def display_price(self, obj):
        return currency_display(obj.price)

    @admin.display(description="Holat", boolean=True)
    def distributed_badge(self, obj):
        return obj.is_distributed


@admin.register(MonthlyOverhead)
class MonthlyOverheadAdmin(ImportExportModelAdmin):
    resource_class = MonthlyOverheadResource
    list_display = ("month_name", "display_communal", "display_tax", "display_vet", "display_total", "distributed_badge")
    list_filter = ("is_distributed",)
    search_fields = ("month_name",)

    @admin.display(description="Kommunal", ordering="total_communal")
    def display_communal(self, obj):
        return currency_display(obj.total_communal)

    @admin.display(description="Yer solig'i", ordering="total_land_tax")
    def display_tax(self, obj):
        return currency_display(obj.total_land_tax)

    @admin.display(description="Veterinar", ordering="total_vet_service")
    def display_vet(self, obj):
        return currency_display(obj.total_vet_service)

    @admin.display(description="Jami")
    def display_total(self, obj):
        return format_html("<strong class=\"chorva-currency\">{}</strong>", fmt(obj.total_overhead))

    @admin.display(description="Taqsimlangan", boolean=True)
    def distributed_badge(self, obj):
        return obj.is_distributed


@admin.register(MonthlyDistribution)
class MonthlyDistributionAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "month_label", "cattle_count",
        "display_feed", "display_worker", "display_total_pb",
    )
    readonly_fields = (
        "created_at", "month_label", "cattle_count",
        "feed_per_bull", "worker_per_bull", "communal_per_bull",
        "land_tax_per_bull", "vet_per_bull", "extra_per_bull",
        "total_worker_pool", "total_feed_pool", "total_extra_pool",
    )
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    @admin.display(description="Ozuqa/buqa")
    def display_feed(self, obj):
        return currency_display(obj.feed_per_bull)

    @admin.display(description="Ishchi/buqa")
    def display_worker(self, obj):
        return currency_display(obj.worker_per_bull)

    @admin.display(description="Jami/buqa")
    def display_total_pb(self, obj):
        return format_html("<strong>{}</strong>", fmt(obj.total_per_bull))


@admin.action(description="Oylik xarajatlarni buqalarga taqsimlash (pb)")
def distribute_expenses_action(modeladmin, request, queryset):
    try:
        result = distribute_monthly_expenses(queryset)
        messages.success(request, result.message())
    except ValueError as exc:
        messages.warning(request, str(exc))


@admin.register(Cattle)
class CattleAdmin(ImportExportModelAdmin):
    resource_class = CattleResource
    list_display = (
        "id", "photo_thumbnail", "purchase_date",
        "display_purchase_price", "initial_weight_kg",
        "display_weight_gained", "display_monthly_feed",
        "display_total_cost",
    )
    list_display_links = ("id", "photo_thumbnail")
    readonly_fields = (
        "weight_gained_display", "operating_cost_display",
        "total_cost_display", "total_value_display", "photo_preview",
    )
    actions = [distribute_expenses_action]
    date_hierarchy = "purchase_date"
    list_per_page = 20
    search_fields = ("id",)

    fieldsets = (
        ("Asosiy ma'lumotlar", {
            "fields": (
                "purchase_date", "photo", "photo_preview",
                "purchase_price", "initial_weight_kg", "current_weight_kg",
                "weight_gained_display",
            ),
            "classes": ("wide",),
        }),
        ("Ozuqa xarajati", {
            "fields": ("daily_feed_cost", "monthly_feed_cost"),
            "description": "Kunlik yoki oylik summani kiriting — ikkinchisi avtomatik hisoblanadi (×30).",
        }),
        ("Avtomatlashtirilgan xarajatlar (pb)", {
            "fields": (
                "worker_salary_pb", "communal_pb", "land_tax_pb",
                "vet_service", "extra_charge_pb",
            ),
            "description": "«Oylik xarajatlarni taqsimlash» amali orqali to'ldiriladi.",
        }),
        ("Umumiy hisob", {
            "fields": ("operating_cost_display", "total_cost_display", "total_value_display"),
        }),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "export-excel/",
                self.admin_site.admin_view(self.export_excel_view),
                name="farm_cattle_export_excel",
            ),
        ]
        return custom + urls

    def export_excel_view(self, request):
        buffer = export_workbook()
        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="chorva_export.xlsx"'
        return response

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["export_excel_url"] = reverse("admin:farm_cattle_export_excel")
        stats = get_dashboard_stats()
        extra_context["farm_quick_stats"] = {
            "cattle": stats["cattle_count"],
            "pending_extra": stats["pending_extra_count"],
            "feed_used": stats["feed_inventory_used"],
        }
        return super().changelist_view(request, extra_context=extra_context)

    @admin.display(description="Rasm")
    def photo_thumbnail(self, obj):
        if not obj or not obj.photo:
            return empty_cell()
        try:
            return format_html(
                '<img src="{}" class="chorva-thumbnail" alt="Buqa #{}"/>',
                obj.photo.url, obj.pk,
            )
        except (ValueError, OSError):
            return empty_cell()

    @admin.display(description="Rasm ko'rinishi")
    def photo_preview(self, obj):
        if not obj or not obj.photo:
            return "Rasm yuklanmagan"
        try:
            return format_html(
                '<img src="{}" style="max-width:320px;border-radius:12px;border:2px solid #dee2e6;"/>',
                obj.photo.url,
            )
        except (ValueError, OSError):
            return "Rasm fayli topilmadi"

    @admin.display(description="Sotib olingan narx", ordering="purchase_price")
    def display_purchase_price(self, obj):
        return currency_display(obj.purchase_price)

    @admin.display(description="Vazn o'sishi")
    def display_weight_gained(self, obj):
        gain = obj.weight_gained
        if gain and gain > 0:
            return format_html('<span class="chorva-badge-gain">+{} kg</span>', gain)
        return "—"

    @admin.display(description="Oylik ozuqa", ordering="monthly_feed_cost")
    def display_monthly_feed(self, obj):
        return currency_display(obj.monthly_feed_cost)

    @admin.display(description="Jami xarajat")
    def display_total_cost(self, obj):
        return format_html("<strong class=\"chorva-currency\">{}</strong>", fmt(obj.total_cost_to_date))

    @admin.display(description="Vazn o'sishi (kg)")
    def weight_gained_display(self, obj):
        if not obj:
            return "—"
        return f"{obj.weight_gained} kg" if obj.weight_gained else "—"

    @admin.display(description="Ishlash xarajatlari (sotib olishsiz)")
    def operating_cost_display(self, obj):
        if not obj:
            return "—"
        return fmt(obj.operating_cost)

    @admin.display(description="Jami xarajatlar")
    def total_cost_display(self, obj):
        if not obj:
            return "—"
        return fmt(obj.total_cost_to_date)

    @admin.display(description="Bir oydan keyingi buqa narxi")
    def total_value_display(self, obj):
        if not obj:
            return "—"
        return format_html(
            '<strong style="font-size:1.2em;color:#2d6a4f;">{}</strong>',
            fmt(obj.total_value_after_month),
        )
