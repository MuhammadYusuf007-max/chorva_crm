from import_export import fields, resources
from import_export.widgets import ForeignKeyWidget

from .models import Cattle, ExtraExpense, FeedInventory, FeedType, MonthlyOverhead, Worker
from .utils import parse_uz_number, parse_weight_kg


class WorkerResource(resources.ModelResource):
    class Meta:
        model = Worker
        fields = ("id", "name", "base_salary", "bonus_charge", "food_allowance")
        export_order = fields
        import_id_fields = ("name",)


class FeedTypeResource(resources.ModelResource):
    class Meta:
        model = FeedType
        fields = ("id", "name")
        import_id_fields = ("name",)


class FeedInventoryResource(resources.ModelResource):
    feed_type = fields.Field(
        column_name="feed_type",
        attribute="feed_type",
        widget=ForeignKeyWidget(FeedType, "name"),
    )

    class Meta:
        model = FeedInventory
        fields = (
            "id", "feed_type", "purchase_date", "quantity_bags",
            "price_per_bag", "stock_remaining",
        )
        export_order = fields


class ExtraExpenseResource(resources.ModelResource):
    class Meta:
        model = ExtraExpense
        fields = ("id", "name", "date_incurred", "price", "is_distributed")
        export_order = fields


class MonthlyOverheadResource(resources.ModelResource):
    class Meta:
        model = MonthlyOverhead
        fields = (
            "id", "month_name", "total_communal",
            "total_land_tax", "total_vet_service", "is_distributed",
        )
        export_order = fields


class CattleResource(resources.ModelResource):
    class Meta:
        model = Cattle
        fields = (
            "id", "purchase_date", "purchase_price",
            "initial_weight_kg", "current_weight_kg",
            "daily_feed_cost", "monthly_feed_cost",
            "worker_salary_pb", "communal_pb", "land_tax_pb",
            "vet_service", "extra_charge_pb",
        )
        export_order = fields

    def dehydrate_purchase_price(self, cattle):
        return float(cattle.purchase_price or 0)

    def import_field(self, field, obj, data, is_m2m=False, **kwargs):
        if field.column_name in ("purchase_price", "daily_feed_cost", "monthly_feed_cost"):
            val = data.get(field.column_name)
            if val is not None:
                setattr(obj, field.attribute, parse_uz_number(val))
            return
        if field.column_name in ("initial_weight_kg", "current_weight_kg"):
            val = data.get(field.column_name)
            if val is not None:
                setattr(obj, field.attribute, parse_weight_kg(val))
            return
        super().import_field(field, obj, data, is_m2m, **kwargs)
