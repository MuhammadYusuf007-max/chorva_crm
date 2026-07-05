import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def format_som(value):
    """Format decimal as Uzbek som currency string."""
    if value is None:
        return "0 so'm"
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        return "0 so'm"
    return f"{amount:,.0f} so'm".replace(",", " ")


def parse_uz_number(value):
    """Parse '15 000 000', '2500som pkg', or numeric values."""
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))
    if isinstance(value, datetime):
        return None
    if isinstance(value, date):
        return None

    text = str(value).strip().lower()
    text = re.sub(r"[^\d,.\s-]", "", text)
    text = text.replace(" ", "").replace(",", "")
    if not text:
        return Decimal("0")
    try:
        return Decimal(text)
    except InvalidOperation:
        return Decimal("0")


def parse_weight_kg(value):
    """Parse '350kg' or decimal weight."""
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))
    text = str(value).strip().lower().replace("kg", "").replace(" ", "")
    try:
        return Decimal(text)
    except InvalidOperation:
        return Decimal("0")


def parse_excel_date(value):
    """Convert Excel cell to date."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None
