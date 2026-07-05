from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from .models import (
    Cattle,
    ExtraExpense,
    FeedInventory,
    MonthlyDistribution,
    MonthlyOverhead,
    Worker,
)
from .utils import format_som


def get_worker_total():
    return sum(w.total_monthly_cost for w in Worker.objects.all())


def get_pending_extra_total():
    return (
        ExtraExpense.objects.filter(is_distributed=False)
        .aggregate(total=Sum("price"))["total"]
        or Decimal("0")
    )


def get_feed_inventory_used_total():
    return sum(item.total_spent_on_used_feed for item in FeedInventory.objects.all())


def get_latest_overhead():
    return MonthlyOverhead.objects.filter(is_distributed=False).order_by("-id").first()


def get_cattle_cost_breakdown():
    """Return chart labels and values for cost breakdown per category."""
    qs = Cattle.objects.all()
    return {
        "purchase": qs.aggregate(t=Sum("purchase_price"))["t"] or Decimal("0"),
        "feed": qs.aggregate(t=Sum("monthly_feed_cost"))["t"] or Decimal("0"),
        "workers": qs.aggregate(t=Sum("worker_salary_pb"))["t"] or Decimal("0"),
        "communal": qs.aggregate(t=Sum("communal_pb"))["t"] or Decimal("0"),
        "land_tax": qs.aggregate(t=Sum("land_tax_pb"))["t"] or Decimal("0"),
        "vet": qs.aggregate(t=Sum("vet_service"))["t"] or Decimal("0"),
        "extra": qs.aggregate(t=Sum("extra_charge_pb"))["t"] or Decimal("0"),
    }


def get_dashboard_stats():
    cattle_qs = Cattle.objects.all()
    cattle_count = cattle_qs.count()
    breakdown = get_cattle_cost_breakdown()
    total_all_costs = sum(breakdown.values())
    overhead = MonthlyOverhead.objects.order_by("-id").first()

    return {
        "cattle_count": cattle_count,
        "worker_count": Worker.objects.count(),
        "feed_types_count": FeedInventory.objects.values("feed_type").distinct().count(),
        "total_purchase": breakdown["purchase"],
        "total_feed_cost": breakdown["feed"],
        "total_all_costs": total_all_costs,
        "worker_total": get_worker_total(),
        "extra_total": get_pending_extra_total(),
        "overhead_total": overhead.total_overhead if overhead else Decimal("0"),
        "feed_inventory_used": get_feed_inventory_used_total(),
        "overhead_month": overhead.month_name if overhead else None,
        "avg_cost_per_cattle": (total_all_costs / cattle_count) if cattle_count else Decimal("0"),
        "recent_cattle": list(cattle_qs[:8]),
        "cost_breakdown": breakdown,
        "chart_labels": [
            "Sotib olish",
            "Ozuqa",
            "Ishchilar",
            "Kommunal",
            "Yer solig'i",
            "Veterinar",
            "Extra",
        ],
        "chart_values": [
            float(breakdown["purchase"]),
            float(breakdown["feed"]),
            float(breakdown["workers"]),
            float(breakdown["communal"]),
            float(breakdown["land_tax"]),
            float(breakdown["vet"]),
            float(breakdown["extra"]),
        ],
        "pending_distributions": MonthlyOverhead.objects.filter(is_distributed=False).count(),
        "pending_extra_count": ExtraExpense.objects.filter(is_distributed=False).count(),
    }


class DistributionResult:
    def __init__(self, cattle_count, per_bull, month_label, cleared_extras):
        self.cattle_count = cattle_count
        self.per_bull = per_bull
        self.month_label = month_label
        self.cleared_extras = cleared_extras

    def message(self):
        pb = self.per_bull
        return (
            f"{self.month_label}: {self.cattle_count} ta buqaga xarajatlar qo'shildi. "
            f"Ozuqa: {format_som(pb['feed'])}, Ishchi: {format_som(pb['workers'])}, "
            f"Kommunal: {format_som(pb['communal'])}, Extra: {format_som(pb['extra'])} / buqa. "
            f"{self.cleared_extras} ta qo'shimcha xarajat yopildi."
        )


def distribute_monthly_expenses(cattle_queryset, overhead=None):
    """
    Excel logic: divide monthly totals by cattle count and ADD to each bull's pb fields.
    Marks extras/overhead as distributed; records audit trail.
    """
    cattle_list = list(cattle_queryset)
    cattle_count = len(cattle_list)
    if cattle_count == 0:
        raise ValueError("Kamida bitta buqa tanlang.")

    if overhead is None:
        overhead = get_latest_overhead()

    worker_total = get_worker_total()
    extra_qs = ExtraExpense.objects.filter(is_distributed=False)
    extra_total = extra_qs.aggregate(total=Sum("price"))["total"] or Decimal("0")
    feed_total = get_feed_inventory_used_total()

    worker_pb = worker_total / cattle_count
    extra_pb = extra_total / cattle_count
    feed_pb = feed_total / cattle_count
    communal_pb = (overhead.total_communal / cattle_count) if overhead else Decimal("0")
    tax_pb = (overhead.total_land_tax / cattle_count) if overhead else Decimal("0")
    vet_pb = (overhead.total_vet_service / cattle_count) if overhead else Decimal("0")

    per_bull = {
        "feed": feed_pb,
        "workers": worker_pb,
        "communal": communal_pb,
        "land_tax": tax_pb,
        "vet": vet_pb,
        "extra": extra_pb,
    }

    for buqa in cattle_list:
        buqa.monthly_feed_cost = (buqa.monthly_feed_cost or 0) + feed_pb
        buqa.worker_salary_pb = (buqa.worker_salary_pb or 0) + worker_pb
        buqa.communal_pb = (buqa.communal_pb or 0) + communal_pb
        buqa.land_tax_pb = (buqa.land_tax_pb or 0) + tax_pb
        buqa.vet_service = (buqa.vet_service or 0) + vet_pb
        buqa.extra_charge_pb = (buqa.extra_charge_pb or 0) + extra_pb
        buqa.save()

    cleared = extra_qs.update(is_distributed=True)
    if overhead:
        overhead.is_distributed = True
        overhead.save(update_fields=["is_distributed"])

    month_label = overhead.month_name if overhead else timezone.localdate().strftime("%B %Y")

    MonthlyDistribution.objects.create(
        month_label=month_label,
        cattle_count=cattle_count,
        feed_per_bull=feed_pb,
        worker_per_bull=worker_pb,
        communal_per_bull=communal_pb,
        land_tax_per_bull=tax_pb,
        vet_per_bull=vet_pb,
        extra_per_bull=extra_pb,
        total_worker_pool=worker_total,
        total_feed_pool=feed_total,
        total_extra_pool=extra_total,
    )

    return DistributionResult(cattle_count, per_bull, month_label, cleared)
