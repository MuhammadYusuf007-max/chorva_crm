from decimal import Decimal

from django.db import models

from .utils import format_som


class Worker(models.Model):
    name = models.CharField(max_length=100, verbose_name="Ishchining ismi")
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Asosiy oylik")
    bonus_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Bonus / Jarima")
    food_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Oziq-ovqat puli")

    @property
    def total_monthly_cost(self):
        return (self.base_salary or 0) + (self.bonus_charge or 0) + (self.food_allowance or 0)

    class Meta:
        verbose_name = "Ishchi"
        verbose_name_plural = "1. Ishchilar (Xodimlar)"
        ordering = ["name"]

    def __str__(self):
        return self.name


class FeedType(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Ozuqa nomi (Masalan: Kunjara, Kepak)")

    class Meta:
        verbose_name = "Ozuqa turi"
        verbose_name_plural = "2. Ozuqa Turlari"
        ordering = ["name"]

    def __str__(self):
        return self.name


class FeedInventory(models.Model):
    feed_type = models.ForeignKey(FeedType, on_delete=models.CASCADE, verbose_name="Ozuqa turi")
    purchase_date = models.DateField(verbose_name="Olingan sana")
    quantity_bags = models.IntegerField(default=0, verbose_name="Qop soni (Jami)")
    price_per_bag = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="1 Qop narxi (so'm)")
    stock_remaining = models.IntegerField(default=0, verbose_name="Qolgan ozuqa zahirasi (qop)")

    @property
    def used_quantity(self):
        return (self.quantity_bags or 0) - (self.stock_remaining or 0)

    @property
    def total_spent_on_used_feed(self):
        return self.used_quantity * (self.price_per_bag or 0)

    def save(self, *args, **kwargs):
        if self._state.adding and self.stock_remaining == 0 and self.quantity_bags:
            self.stock_remaining = self.quantity_bags
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Ozuqa"
        verbose_name_plural = "3. Ozuqa Ombori (Yem)"
        ordering = ["-purchase_date"]

    def __str__(self):
        return f"{self.feed_type.name} - {self.purchase_date}"


class ExtraExpense(models.Model):
    name = models.CharField(max_length=100, verbose_name="Qo'shimcha xarajat nomi (Zanjir, Tuz, k.k)")
    date_incurred = models.DateField(verbose_name="Xarajat qilingan sana")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Summasi")
    is_distributed = models.BooleanField(default=False, verbose_name="Taqsimlangan")

    class Meta:
        verbose_name = "Qo'shimcha Xarajat"
        verbose_name_plural = "4. Qo'shimcha Xarajatlar"
        ordering = ["-date_incurred"]

    def __str__(self):
        return f"{self.name} - {format_som(self.price)}"


class MonthlyOverhead(models.Model):
    month_name = models.CharField(max_length=50, verbose_name="Qaysi oy uchun? (Masalan: Mart 2026)")
    total_communal = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Jami Kommunal (Svet, Gaz, Wifi)")
    total_land_tax = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Jami Yer solig'i (Oylik)")
    total_vet_service = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Jami Veterinar xizmati")
    is_distributed = models.BooleanField(default=False, verbose_name="Taqsimlangan")

    @property
    def total_overhead(self):
        return (self.total_communal or 0) + (self.total_land_tax or 0) + (self.total_vet_service or 0)

    class Meta:
        verbose_name = "Oylik Umumiy Xarajat"
        verbose_name_plural = "6. Oylik Umumiy Xarajatlar (Svet, Soliq)"
        ordering = ["-id"]

    def __str__(self):
        status = " ✓" if self.is_distributed else ""
        return f"{self.month_name} xarajatlari{status}"


class MonthlyDistribution(models.Model):
    """Audit log: records each monthly expense distribution run."""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Sana")
    month_label = models.CharField(max_length=50, verbose_name="Oy")
    cattle_count = models.PositiveIntegerField(verbose_name="Buqalar soni")
    feed_per_bull = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    worker_per_bull = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    communal_per_bull = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    land_tax_per_bull = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vet_per_bull = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    extra_per_bull = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_worker_pool = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_feed_pool = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_extra_pool = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Oylik taqsimlash tarixi"
        verbose_name_plural = "7. Taqsimlash tarixi"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.month_label} — {self.cattle_count} buqa"

    @property
    def total_per_bull(self):
        return (
            self.feed_per_bull + self.worker_per_bull + self.communal_per_bull
            + self.land_tax_per_bull + self.vet_per_bull + self.extra_per_bull
        )


class Cattle(models.Model):
    purchase_date = models.DateField(verbose_name="Sotib olingan sana")
    photo = models.ImageField(upload_to="cattle_photos/", null=True, blank=True, verbose_name="Rasmi")
    purchase_price = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name="Sotib olingan narxi")

    initial_weight_kg = models.DecimalField(max_digits=6, decimal_places=2, default=0, verbose_name="Olingandagi og'irligi (kg)")
    current_weight_kg = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name="Hozirgi og'irligi (kg)")

    daily_feed_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Bir kunlik ozuqa summasi")
    monthly_feed_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Bir oylik ozuqa summasi")
    worker_salary_pb = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Xodimlar oyligi (Har bir buqaga)")
    communal_pb = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Kommunal to'lov (Har bir buqaga)")
    land_tax_pb = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Yer solig'i (Har bir buqaga)")
    vet_service = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Veterinar xizmati")
    extra_charge_pb = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Qo'shimcha xarajatlar (Har bir buqaga)")

    @property
    def weight_gained(self):
        if self.current_weight_kg and self.initial_weight_kg:
            return self.current_weight_kg - self.initial_weight_kg
        return Decimal("0")

    @property
    def operating_cost(self):
        """All costs except purchase price."""
        return (
            (self.monthly_feed_cost or 0)
            + (self.worker_salary_pb or 0)
            + (self.communal_pb or 0)
            + (self.land_tax_pb or 0)
            + (self.vet_service or 0)
            + (self.extra_charge_pb or 0)
        )

    @property
    def total_cost_to_date(self):
        return (self.purchase_price or 0) + self.operating_cost

    @property
    def total_value_after_month(self):
        return self.total_cost_to_date

    def sync_feed_costs(self):
        """Keep daily/monthly feed in sync (Excel: daily × 30 ≈ monthly)."""
        if self.monthly_feed_cost and not self.daily_feed_cost:
            self.daily_feed_cost = self.monthly_feed_cost / Decimal("30")
        elif self.daily_feed_cost and not self.monthly_feed_cost:
            self.monthly_feed_cost = self.daily_feed_cost * Decimal("30")

    def save(self, *args, **kwargs):
        self.sync_feed_costs()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Buqa"
        verbose_name_plural = "5. Asosiy Chorva (Buqalar)"
        ordering = ["-purchase_date"]

    def __str__(self):
        return f"Buqa #{self.id} ({self.purchase_date})"

    @classmethod
    def total_feed_cost_from_inventory(cls):
        return sum(item.total_spent_on_used_feed for item in FeedInventory.objects.all())
