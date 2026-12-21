from __future__ import annotations

import io
import logging
import math
import re
import threading
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

from travel_planner.api.pdf_itinerary import (
    escape_markup,
    render_itinerary,
)
from travel_planner.api.schemas import PlanResponse

logger = logging.getLogger("travel_planner.api")

FONT_DIR = Path(__file__).resolve().parent / "fonts"

_FONT_FILES = {
    "LiberationSans": "LiberationSans-Regular.ttf",
    "LiberationSans-Bold": "LiberationSans-Bold.ttf",
    "LiberationSans-Italic": "LiberationSans-Italic.ttf",
    "LiberationSans-BoldItalic": "LiberationSans-BoldItalic.ttf",
}

_FONT_LOCK = threading.Lock()
_FONTS_REGISTERED = False
_FONT_FAMILY = "Helvetica"

MARGIN = 18 * mm
CONTENT_WIDTH = A4[0] - (2 * MARGIN)

INK = colors.HexColor("#0A0F1A")
PAPER = colors.HexColor("#FAF8F2")
MUTED = colors.HexColor("#5B6472")
PRIMARY = colors.HexColor("#EA580C")
BORDER = colors.HexColor("#D9D2C3")
ROW_ALT = colors.HexColor("#FBF8F1")
TOTAL_BG = colors.HexColor("#FFF1E6")

_SAFE_RANGES = (
    (0x20, 0x7E),
    (0xA0, 0x24F),
    (0x2B0, 0x2FF),
    (0x370, 0x4FF),
    (0x2000, 0x206F),
    (0x20A0, 0x20CF),
    (0x2100, 0x214F),
    (0x2190, 0x21FF),
    (0x2200, 0x22FF),
)

_DETAIL_LABELS = {
    "meals": "Meals",
    "fuel_distance_km": "Fuel distance (km)",
    "round_trip": "Round trip",
    "fuel_price_per_litre": "Fuel price per litre",
    "fuel_kmpl": "Fuel economy (km per litre)",
    "food_per_person_per_meal": "Food per person per meal",
    "hotel_per_day": "Hotel per night",
}


def register_fonts() -> str:
    global _FONTS_REGISTERED, _FONT_FAMILY
    if _FONTS_REGISTERED:
        return _FONT_FAMILY
    with _FONT_LOCK:
        if _FONTS_REGISTERED:
            return _FONT_FAMILY
        try:
            for name, filename in _FONT_FILES.items():
                path = FONT_DIR / filename
                if not path.is_file():
                    raise FileNotFoundError(path)
                pdfmetrics.registerFont(TTFont(name, str(path)))
            pdfmetrics.registerFontFamily(
                "LiberationSans",
                normal="LiberationSans",
                bold="LiberationSans-Bold",
                italic="LiberationSans-Italic",
                boldItalic="LiberationSans-BoldItalic",
            )
            _FONT_FAMILY = "LiberationSans"
        except Exception:  # noqa: BLE001
            logger.warning(
                "Liberation Sans fonts unavailable; falling back to Helvetica"
            )
            _FONT_FAMILY = "Helvetica"
        _FONTS_REGISTERED = True
    return _FONT_FAMILY


def _face(bold: bool = False, italic: bool = False) -> str:
    family = register_fonts()
    if family == "LiberationSans":
        if bold and italic:
            return "LiberationSans-BoldItalic"
        if bold:
            return "LiberationSans-Bold"
        if italic:
            return "LiberationSans-Italic"
        return "LiberationSans"
    if bold and italic:
        return "Helvetica-BoldOblique"
    if bold:
        return "Helvetica-Bold"
    if italic:
        return "Helvetica-Oblique"
    return "Helvetica"


def _glyph_map() -> Any:
    family = register_fonts()
    try:
        font = pdfmetrics.getFont(family)
    except Exception:  # noqa: BLE001
        return None
    return getattr(font.face, "charToGlyph", None)


def sanitize_text(text: Any) -> str:
    if text is None:
        return ""
    value = str(text).replace("\r\n", "\n").replace("\r", "\n")
    glyphs = _glyph_map()
    output: list[str] = []
    for character in value:
        if character in "\n\t":
            output.append(character)
            continue
        code = ord(character)
        if code < 0x20:
            output.append(" ")
            continue
        if glyphs is not None:
            supported = code in glyphs
        else:
            supported = any(
                start <= code <= end for start, end in _SAFE_RANGES
            )
        output.append(character if supported else "?")
    return "".join(output)


def format_indian_number(
    value: Any, maximum_fraction_digits: int = 2
) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "Not returned"
    if not math.isfinite(number):
        return "Not returned"

    negative = number < 0
    number = abs(number)
    rounded = round(number, maximum_fraction_digits)
    if rounded == 0:
        negative = False

    if maximum_fraction_digits > 0:
        formatted = f"{rounded:.{maximum_fraction_digits}f}"
        integer_part, fraction_part = formatted.split(".")
        fraction_part = fraction_part.rstrip("0")
    else:
        integer_part = f"{round(rounded):d}"
        fraction_part = ""

    if len(integer_part) <= 3:
        grouped = integer_part
    else:
        last_three = integer_part[-3:]
        rest = integer_part[:-3]
        groups: list[str] = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        grouped = ",".join([*groups, last_three])

    result = grouped
    if fraction_part:
        result = f"{result}.{fraction_part}"
    if negative:
        result = f"-{result}"
    return result


def format_currency(value: Any) -> str:
    formatted = format_indian_number(value, 2)
    if formatted == "Not returned":
        return formatted
    return f"Rs. {formatted}"


def format_number(value: Any, maximum_fraction_digits: int = 1) -> str:
    return format_indian_number(value, maximum_fraction_digits)


def format_percent(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "Not returned"
    if not math.isfinite(number):
        return "Not returned"
    return f"{format_indian_number(number * 100, 2)}%"


def today_utc() -> date:
    return datetime.now(timezone.utc).date()  # noqa: UP017


def build_export_filename(
    destination: Any, export_date: date | None = None
) -> str:
    day = export_date or today_utc()
    raw = "" if destination is None else str(destination).strip()
    normalized = unicodedata.normalize("NFKD", raw)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    sanitized = re.sub(r"[^A-Za-z0-9]+", "-", ascii_text)
    sanitized = re.sub(r"-{2,}", "-", sanitized).strip("-")
    sanitized = sanitized[:40].strip("-")
    if not sanitized:
        sanitized = "Trip"
    return f"Travel-Plan-{sanitized}-{day.isoformat()}.pdf"


def build_styles() -> dict[str, ParagraphStyle]:
    family = register_fonts()
    styles: dict[str, ParagraphStyle] = {}

    def add(name: str, **overrides: Any) -> None:
        values: dict[str, Any] = {
            "fontName": family,
            "fontSize": 10,
            "leading": 14,
            "textColor": INK,
            "splitLongWords": 1,
        }
        values.update(overrides)
        styles[name] = ParagraphStyle(name, **values)

    add(
        "eyebrow",
        fontName=_face(bold=True),
        fontSize=8,
        leading=10,
        textColor=PRIMARY,
        spaceAfter=4,
    )
    add(
        "title",
        fontName=_face(bold=True),
        fontSize=24,
        leading=28,
        spaceAfter=6,
    )
    add(
        "meta",
        fontSize=8.5,
        leading=12,
        textColor=MUTED,
        spaceAfter=10,
    )
    add(
        "section",
        fontName=_face(bold=True),
        fontSize=15,
        leading=19,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=1,
    )
    add(
        "subheading",
        fontName=_face(bold=True),
        fontSize=11.5,
        leading=15,
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=1,
    )
    add("body", fontSize=10, leading=14, spaceAfter=5)
    add("small", fontSize=8.5, leading=12, textColor=MUTED)
    add(
        "table_header",
        fontName=_face(bold=True),
        fontSize=9,
        leading=12,
        textColor=PAPER,
    )
    add(
        "table_label",
        fontName=_face(bold=True),
        fontSize=9.2,
        leading=12.5,
    )
    add("table_cell", fontSize=9.2, leading=12.5)
    add(
        "table_total",
        fontName=_face(bold=True),
        fontSize=9.2,
        leading=12.5,
    )
    add(
        "quote",
        fontName=_face(italic=True),
        fontSize=9.5,
        leading=13,
        textColor=MUTED,
        leftIndent=12,
        spaceBefore=3,
        spaceAfter=6,
    )
    add(
        "code",
        fontName="Courier",
        fontSize=8.5,
        leading=11,
        leftIndent=8,
        spaceBefore=4,
        spaceAfter=6,
    )
    add(
        "list",
        fontSize=10,
        leading=14,
        leftIndent=14,
        bulletIndent=2,
        bulletFontName=family,
        spaceAfter=2,
    )
    add(
        "heading1",
        fontName=_face(bold=True),
        fontSize=17,
        leading=21,
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=1,
    )
    add(
        "heading2",
        fontName=_face(bold=True),
        fontSize=14,
        leading=18,
        spaceBefore=10,
        spaceAfter=5,
        keepWithNext=1,
    )
    add(
        "heading3",
        fontName=_face(bold=True),
        fontSize=12,
        leading=16,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=1,
    )
    add(
        "heading4",
        fontName=_face(bold=True),
        fontSize=10.5,
        leading=14,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=1,
    )
    add(
        "empty",
        fontName=_face(italic=True),
        fontSize=10,
        leading=14,
        textColor=MUTED,
        spaceAfter=5,
    )
    add("footer", fontSize=8, leading=10, textColor=MUTED)
    return styles


def _text(value: Any, default: str = "—") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _clean(value: Any, default: str = "—") -> str:
    return escape_markup(sanitize_text(_text(value, default)))


def _format_datetime(value: Any) -> str:
    if isinstance(value, datetime):
        moment = value
        if moment.tzinfo is not None:
            moment = moment.astimezone(timezone.utc)  # noqa: UP017
            return moment.strftime("%Y-%m-%d %H:%M UTC")
        return moment.strftime("%Y-%m-%d %H:%M")
    return _text(value, "Not available")


def _kv_table(
    rows: list[tuple[str, str]],
    styles: dict[str, ParagraphStyle],
    label_width: float = 0.32,
) -> LongTable:
    data = [
        [
            Paragraph(_clean(label), styles["table_label"]),
            Paragraph(_clean(value), styles["table_cell"]),
        ]
        for label, value in rows
    ]
    table = LongTable(
        data,
        colWidths=[
            CONTENT_WIDTH * label_width,
            CONTENT_WIDTH * (1 - label_width),
        ],
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDER),
                ("BOX", (0, 0), (-1, -1), 0.4, BORDER),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F7F4EC")),
            ]
        )
    )
    return table


def _styled_data_table(
    data: list[list[Paragraph]],
    col_widths: list[float],
    total_row: int | None = None,
) -> LongTable:
    table = LongTable(
        data,
        colWidths=col_widths,
        repeatRows=1,
        hAlign="LEFT",
    )
    commands: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
    ]
    if total_row is not None:
        commands.extend(
            [
                ("BACKGROUND", (0, total_row), (-1, total_row), TOTAL_BG),
                ("LINEABOVE", (0, total_row), (-1, total_row), 0.8, PRIMARY),
                ("LINEBELOW", (0, total_row), (-1, total_row), 0.8, PRIMARY),
            ]
        )
    table.setStyle(TableStyle(commands))
    return table


def _budget_status(trip: Any) -> str:
    if trip.budget is None:
        return "No budget set"
    if trip.within_budget is True:
        return "Within budget"
    if trip.within_budget is False:
        return "Over budget"
    return "Not set"


def _add_header(
    story: list[Any],
    plan: PlanResponse,
    styles: dict[str, ParagraphStyle],
    destination_name: str,
    export_date: date,
) -> None:
    generation = plan.generation
    provider = _text(getattr(generation, "provider", None), "planning service")
    model = _text(getattr(generation, "model_used", None), "unknown")
    parts = [f"Generated with {provider} ({model})"]
    if getattr(generation, "fallback", False):
        parts.append("fallback data used")
    parts.append(f"Generated {_format_datetime(plan.generated_at)}")
    parts.append(f"Exported {export_date.isoformat()}")
    meta_line = " · ".join(parts)

    story.append(
        KeepTogether(
            [
                Paragraph("Travel Planner", styles["eyebrow"]),
                Paragraph(_clean(destination_name), styles["title"]),
                Paragraph(_clean(meta_line), styles["meta"]),
            ]
        )
    )


def _add_glance(
    story: list[Any],
    trip: Any,
    styles: dict[str, ParagraphStyle],
    destination_name: str,
) -> None:
    costs = trip.costs
    rows = [
        ("Destination", destination_name),
        ("Origin", _text(trip.source_label)),
        ("Distance", f"{format_number(trip.route.distance_km)} km"),
        (
            "Driving time",
            f"{format_number(trip.route.duration_hours)} h one way",
        ),
        ("Travellers", format_number(trip.people, 0)),
        (
            "Days / nights",
            (
                f"{format_number(trip.suggested_days, 0)} day(s), "
                f"{format_number(costs.nights, 0)} night(s)"
            ),
        ),
        ("Start", _text(trip.start_time)),
        ("Arrival", _text(trip.arrival_time)),
        ("Return", _text(trip.return_time)),
        ("Budget status", _budget_status(trip)),
        ("Least possible budget", format_currency(trip.least_possible_budget)),
    ]
    story.append(
        KeepTogether(
            [
                Paragraph("Trip at a glance", styles["section"]),
                _kv_table(rows, styles),
            ]
        )
    )


def _add_route_and_timing(
    story: list[Any],
    trip: Any,
    styles: dict[str, ParagraphStyle],
    destination_name: str,
) -> None:
    rows = [
        ("From", _text(trip.source_label)),
        ("To", destination_name),
        ("Distance", f"{format_number(trip.route.distance_km)} km"),
        (
            "Driving time",
            f"{format_number(trip.route.duration_hours)} h one way",
        ),
        ("Departure", _text(trip.start_time)),
        ("Arrival", _text(trip.arrival_time)),
        ("Return", _text(trip.return_time)),
        ("Travellers", format_number(trip.people, 0)),
        ("Suggested stay", f"{format_number(trip.suggested_days, 0)} day(s)"),
    ]
    story.append(
        KeepTogether(
            [
                Paragraph("Route and timing", styles["section"]),
                _kv_table(rows, styles),
            ]
        )
    )


def _add_budget(
    story: list[Any],
    trip: Any,
    styles: dict[str, ParagraphStyle],
) -> None:
    costs = trip.costs
    rows: list[tuple[str, str]] = [
        ("Estimated total", format_currency(costs.total_estimate))
    ]
    if trip.budget is None:
        rows.append(("Budget", "No budget set"))
    else:
        rows.append(("Budget", format_currency(trip.budget)))
        if trip.within_budget is True:
            rows.append(("Budget status", "Within budget"))
            rows.append(
                (
                    "Spare",
                    format_currency(
                        float(trip.budget) - float(costs.total_estimate)
                    ),
                )
            )
        elif trip.within_budget is False:
            rows.append(("Budget status", "Over budget"))
            rows.append(
                (
                    "Shortfall",
                    format_currency(
                        float(costs.total_estimate) - float(trip.budget)
                    ),
                )
            )
        else:
            rows.append(("Budget status", "Not set"))
    rows.append(("Least possible budget", format_currency(trip.least_possible_budget)))
    story.append(
        KeepTogether(
            [
                Paragraph("Budget", styles["section"]),
                _kv_table(rows, styles),
            ]
        )
    )


def _add_attractions(
    story: list[Any],
    trip: Any,
    styles: dict[str, ParagraphStyle],
) -> None:
    story.append(Paragraph("Attractions", styles["section"]))
    attractions = list(getattr(trip, "attractions", None) or [])
    if not attractions:
        story.append(
            Paragraph(
                escape_markup("No attractions returned for this trip."),
                styles["empty"],
            )
        )
        return

    header = ["Name", "Category", "Typical hours", "Description"]
    data: list[list[Paragraph]] = [
        [Paragraph(escape_markup(cell), styles["table_header"]) for cell in header]
    ]
    for attraction in attractions:
        hours = getattr(attraction, "typical_hours", None)
        hours_text = (
            f"{format_number(hours)} h" if hours is not None else "—"
        )
        cells = [
            _text(getattr(attraction, "name", None), "Unnamed place"),
            _text(getattr(attraction, "category", None)),
            hours_text,
            _text(getattr(attraction, "description", None)),
        ]
        data.append(
            [
                Paragraph(_clean(cell), styles["table_cell"])
                for cell in cells
            ]
        )

    widths = [
        CONTENT_WIDTH * 0.24,
        CONTENT_WIDTH * 0.18,
        CONTENT_WIDTH * 0.14,
        CONTENT_WIDTH * 0.44,
    ]
    story.append(_styled_data_table(data, widths))


def _add_costs(
    story: list[Any],
    trip: Any,
    styles: dict[str, ParagraphStyle],
) -> None:
    story.append(Paragraph("Cost breakdown", styles["section"]))
    costs = trip.costs
    one_day = costs.nights == 0
    rows: list[tuple[str, str, bool]] = []

    def add(label: str, value: str, is_total: bool = False) -> None:
        rows.append((label, value, is_total))

    add("Distance", f"{format_number(costs.distance_km)} km")
    add("Fuel used", f"{format_number(costs.fuel_litres)} L")
    add("Fuel cost", format_currency(costs.fuel_cost))
    add("Food cost", format_currency(costs.food_cost))
    if not one_day:
        add("Hotel cost", format_currency(costs.hotel_cost))
    add("Subtotal", format_currency(costs.total_cost))
    add("Fuel cost (rounded)", format_currency(costs.fuel_cost_rounded))
    add("Food cost (rounded)", format_currency(costs.food_cost_rounded))
    if not one_day:
        add("Hotel cost (rounded)", format_currency(costs.hotel_cost_rounded))
    add(
        f"Buffer ({format_percent(costs.buffer_percent)})",
        format_currency(costs.buffer_cost),
    )
    add("Total estimate", format_currency(costs.total_estimate), True)
    add("Trip days", format_number(costs.trip_days, 0))
    add("Nights", format_number(costs.nights, 0))
    add("Travellers", format_number(costs.people, 0))

    details = getattr(costs, "details", None) or {}
    if isinstance(details, dict):
        for key, value in details.items():
            if key == "nights":
                continue
            label = _DETAIL_LABELS.get(key, str(key).replace("_", " "))
            if key == "round_trip":
                try:
                    display = "Yes" if float(value) == 1 else "No"
                except (TypeError, ValueError):
                    display = str(value)
            elif isinstance(value, (int, float)):
                display = format_number(value, 2)
            else:
                display = str(value)
            add(f"Detail: {label}", display)

    data: list[list[Paragraph]] = [
        [
            Paragraph("Item", styles["table_header"]),
            Paragraph("Value", styles["table_header"]),
        ]
    ]
    total_row: int | None = None
    for position, (label, value, is_total) in enumerate(rows, start=1):
        cell_style = (
            styles["table_total"] if is_total else styles["table_cell"]
        )
        if is_total:
            total_row = position
        data.append(
            [
                Paragraph(_clean(label), cell_style),
                Paragraph(_clean(value), cell_style),
            ]
        )

    story.append(
        _styled_data_table(
            data,
            [CONTENT_WIDTH * 0.55, CONTENT_WIDTH * 0.45],
            total_row=total_row,
        )
    )


def _add_warnings(
    story: list[Any],
    plan: PlanResponse,
    styles: dict[str, ParagraphStyle],
) -> None:
    story.append(Paragraph("Notes and warnings", styles["section"]))
    messages = [
        str(message).strip()
        for message in (plan.warnings or [])
        if str(message).strip()
    ]
    if messages:
        list_style = styles.get("list", styles["body"])
        for message in messages:
            story.append(
                Paragraph(
                    _clean(message),
                    list_style,
                    bulletText="•",
                )
            )
        return
    if getattr(plan.generation, "fallback", False):
        story.append(
            Paragraph(
                escape_markup(
                    "Some live data was unavailable, so this plan uses fallback "
                    "data where shown. The plan is still usable."
                ),
                styles["body"],
            )
        )
        return
    story.append(Paragraph(escape_markup("No warnings."), styles["empty"]))


def _add_itinerary(
    story: list[Any],
    plan: PlanResponse,
    styles: dict[str, ParagraphStyle],
) -> None:
    story.append(Paragraph("Your itinerary", styles["section"]))
    itinerary_text = sanitize_text(plan.itinerary or "")
    story.extend(render_itinerary(itinerary_text, styles, CONTENT_WIDTH))


def render_plan_pdf(
    plan: PlanResponse, *, export_date: date | None = None
) -> bytes:
    day = export_date or today_utc()
    styles = build_styles()
    family = register_fonts()
    destination = getattr(plan.trip.destination, "name", "") or ""
    destination_name = _text(destination, "Your trip")

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title=f"Travel Plan - {sanitize_text(destination_name)}",
        author="Travel Planner",
        subject="Prepared trip itinerary",
    )

    def draw_footer(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        canvas.setFont(family, 8)
        canvas.setFillColor(MUTED)
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.4)
        canvas.line(MARGIN, 13 * mm, A4[0] - MARGIN, 13 * mm)
        canvas.drawString(MARGIN, 9 * mm, f"Exported {day.isoformat()}")
        canvas.drawRightString(
            A4[0] - MARGIN,
            9 * mm,
            f"Travel Planner · Page {canvas.getPageNumber()}",
        )
        canvas.restoreState()

    story: list[Any] = []
    _add_header(story, plan, styles, destination_name, day)
    _add_glance(story, plan.trip, styles, destination_name)
    _add_route_and_timing(story, plan.trip, styles, destination_name)
    _add_budget(story, plan.trip, styles)
    _add_attractions(story, plan.trip, styles)
    _add_costs(story, plan.trip, styles)
    _add_warnings(story, plan, styles)
    _add_itinerary(story, plan, styles)
    story.append(Spacer(1, 6))

    document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    return buffer.getvalue()
