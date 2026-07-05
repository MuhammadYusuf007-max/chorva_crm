"""Import/export chorva.xlsx workbook — mirrors original Excel sheet layout."""

from datetime import date
from decimal import Decimal
from io import BytesIO

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from django.db import transaction

from .models import Cattle, ExtraExpense, FeedInventory, FeedType, Worker
from .utils import format_som, parse_excel_date, parse_uz_number, parse_weight_kg

HEADER_FILL = PatternFill("solid", fgColor="2D6A4F")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=12)


def _style_header_row(ws, row_num, col_count):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_num, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _auto_width(ws):
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = min(length + 3, 40)


def export_workbook():
    """Build Excel workbook matching chorva.xlsx structure."""
    wb = openpyxl.Workbook()

    # --- Sheet 1: Buqalar (Лист1) ---
    ws = wb.active
    ws.title = "Buqalar"
    headers = [
        "Olingan sana", "Rasm", "Narx", "Molning olingandagi og'irligi",
        "Bir kunlik ozuqa summasi", "Bir oylik ozuqa summasi",
        "Xodimlar oyligi pb", "Kommunal pb", "Yer soligi",
        "Veterinar xizmati", "Extra charge", "Og'irligi (kg)",
        "Bir oydan keyingi buqaning narxi",
    ]
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))

    for c in Cattle.objects.all():
        ws.append([
            c.purchase_date,
            c.photo.name if c.photo else "",
            float(c.purchase_price or 0),
            float(c.initial_weight_kg or 0),
            float(c.daily_feed_cost or 0),
            float(c.monthly_feed_cost or 0),
            float(c.worker_salary_pb or 0),
            float(c.communal_pb or 0),
            float(c.land_tax_pb or 0),
            float(c.vet_service or 0),
            float(c.extra_charge_pb or 0),
            float(c.current_weight_kg or 0),
            float(c.total_value_after_month),
        ])
    _auto_width(ws)

    # --- Sheet 2: Yem ---
    ws2 = wb.create_sheet("Yem")
    ws2.append(["Ozuqa turi", "Olingan sana", "Qop", "Price", "Ozuqa zahirasi", "Ishlatilgan qop soni"])
    _style_header_row(ws2, 1, 6)
    for item in FeedInventory.objects.select_related("feed_type"):
        ws2.append([
            item.feed_type.name,
            item.purchase_date,
            item.quantity_bags,
            float(item.price_per_bag or 0),
            item.stock_remaining,
            item.used_quantity,
        ])
    _auto_width(ws2)

    # --- Sheet 3: Xodimlar oyligi ---
    ws3 = wb.create_sheet("Xodimlar oyligi")
    ws3.append(["Ism", "Oylik", "Bonus/charge", "Oziq ovqat"])
    _style_header_row(ws3, 1, 4)
    for w in Worker.objects.all():
        ws3.append([
            w.name,
            float(w.base_salary or 0),
            float(w.bonus_charge or 0),
            float(w.food_allowance or 0),
        ])
    _auto_width(ws3)

    # --- Sheet 4: Extra harajat ---
    ws4 = wb.create_sheet("Extra harajat")
    ws4.append(["Extra charge", "Olingan sana", "Price"])
    _style_header_row(ws4, 1, 3)
    for e in ExtraExpense.objects.filter(is_distributed=False):
        ws4.append([e.name, e.date_incurred, float(e.price or 0)])
    _auto_width(ws4)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def _col_index(headers, *keywords):
    for i, h in enumerate(headers):
        h_lower = str(h).lower()
        if all(k in h_lower for k in keywords):
            return i
    return None


@transaction.atomic
def import_workbook(path):
    """Import data from chorva.xlsx file path. Returns summary dict."""
    wb = openpyxl.load_workbook(path, data_only=True)
    stats = {"workers": 0, "feed": 0, "cattle": 0, "extra": 0}

    # Workers — match sheet by name containing 'xodim'
    for sheet_name in wb.sheetnames:
        if "xodim" in sheet_name.lower():
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]:
                    continue
                name = str(row[0]).strip()
                if not name or name.startswith("Oziq"):
                    continue
                Worker.objects.update_or_create(
                    name=name,
                    defaults={
                        "base_salary": parse_uz_number(row[1]) if len(row) > 1 else 0,
                        "bonus_charge": parse_uz_number(row[2]) if len(row) > 2 else 0,
                        "food_allowance": parse_uz_number(row[3]) if len(row) > 3 else 0,
                    },
                )
                stats["workers"] += 1

    # Feed — sheet containing 'yem'
    for sheet_name in wb.sheetnames:
        if "yem" in sheet_name.lower():
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]:
                    continue
                feed_name = str(row[0]).strip()
                if feed_name.lower().startswith("yem") or feed_name.lower().startswith("har"):
                    continue
                purchase_date = parse_excel_date(row[1]) if len(row) > 1 else None
                if not purchase_date:
                    continue
                feed_type, _ = FeedType.objects.get_or_create(name=feed_name.strip())
                qty = int(parse_uz_number(row[2])) if len(row) > 2 else 0
                price = parse_uz_number(row[3]) if len(row) > 3 else 0
                stock = int(parse_uz_number(row[4])) if len(row) > 4 else qty
                FeedInventory.objects.create(
                    feed_type=feed_type,
                    purchase_date=purchase_date,
                    quantity_bags=qty,
                    price_per_bag=price,
                    stock_remaining=stock,
                )
                stats["feed"] += 1

    # Extra expenses
    for sheet_name in wb.sheetnames:
        if "extra" in sheet_name.lower() or "harajat" in sheet_name.lower():
            if "xodim" in sheet_name.lower():
                continue
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or not row[0]:
                    continue
                name = str(row[0]).strip()
                if name.lower() in ("extra charge",):
                    continue
                expense_date = parse_excel_date(row[1]) if len(row) > 1 else date.today()
                price = parse_uz_number(row[2]) if len(row) > 2 else 0
                if price <= 0 and not name:
                    continue
                ExtraExpense.objects.create(
                    name=name,
                    date_incurred=expense_date or date.today(),
                    price=price,
                )
                stats["extra"] += 1

    # Cattle — first sheet or sheet with buqa/cattle headers
    cattle_sheet = wb.sheetnames[0]
    ws = wb[cattle_sheet]
    headers = [str(c.value or "").lower() for c in ws[1]]
    if _col_index(headers, "olingan", "sana") is not None:
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            purchase_date = parse_excel_date(row[_col_index(headers, "olingan", "sana")])
            if not purchase_date:
                continue
            narx_i = _col_index(headers, "narx")
            weight_i = _col_index(headers, "olingandagi") or _col_index(headers, "og'irligi")
            daily_i = _col_index(headers, "kunlik", "ozu") or _col_index(headers, "kunlik", "ozuv")
            monthly_i = _col_index(headers, "oylik", "ozu") or _col_index(headers, "oylik", "ozuv")
            current_i = _col_index(headers, "hozirgi") or _col_index(headers, "og'irligi (kg)")
            Cattle.objects.create(
                purchase_date=purchase_date,
                purchase_price=parse_uz_number(row[narx_i]) if narx_i is not None else 0,
                initial_weight_kg=parse_weight_kg(row[weight_i]) if weight_i is not None else 0,
                daily_feed_cost=parse_uz_number(row[daily_i]) if daily_i is not None else 0,
                monthly_feed_cost=parse_uz_number(row[monthly_i]) if monthly_i is not None else 0,
                current_weight_kg=parse_weight_kg(row[current_i]) if current_i is not None and row[current_i] else None,
            )
            stats["cattle"] += 1

    return stats
