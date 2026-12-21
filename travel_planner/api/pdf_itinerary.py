from __future__ import annotations

import re
from typing import Any

from reportlab.lib import colors
from reportlab.platypus import (
    HRFlowable,
    LongTable,
    Paragraph,
    Preformatted,
    TableStyle,
)

EMPTY_ITINERARY_TEXT = "No itinerary text was returned for this trip."

_INLINE_PATTERN = re.compile(
    r"(`[^`\n]+`|\[[^\]]+\]\([^)\s]+\)|\*\*[^*\n]+\*\*|~~[^~\n]+~~|\*[^*\n]+\*)"
)
_LINK_PATTERN = re.compile(r"^\[([^\]]+)\]\(([^)\s]+)\)$")
_HR_PATTERN = re.compile(r"^[=\-_*]{3,}$")
_DAY_PATTERN = re.compile(r"^Day\s+\d+:$", re.IGNORECASE)
_SECTION_HEADING_PATTERN = re.compile(r"^[A-Z][A-Z0-9 &/()'.,:-]{2,}$")
_HASH_HEADING_PATTERN = re.compile(r"^(#+)\s*(.*)$")
_LIST_ITEM_PATTERN = re.compile(r"^(?:[-*+]|\d+[.)])\s+(.*)$")
_TABLE_DIVIDER_CELL_PATTERN = re.compile(r"^:?-{3,}:?$")

_SAFE_LINK_PREFIXES = ("http://", "https://", "mailto:")
_BORDER_COLOR = colors.HexColor("#D9D2C3")
_HEADER_BG = colors.HexColor("#0A0F1A")
_ROW_ALT = colors.HexColor("#FBF8F1")


def escape_markup(text: Any) -> str:
    value = "" if text is None else str(text)
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def _apply_inline(escaped: str) -> str:
    parts: list[str] = []
    last_index = 0
    for match in _INLINE_PATTERN.finditer(escaped):
        if match.start() > last_index:
            parts.append(escaped[last_index : match.start()])
        token = match.group(0)
        if token.startswith("`"):
            inner = token[1:-1]
            parts.append(f'<font name="Courier">{inner}</font>')
        elif token.startswith("["):
            link = _LINK_PATTERN.match(token)
            if link:
                label = link.group(1)
                target = link.group(2)
                if target.lower().startswith(_SAFE_LINK_PREFIXES):
                    parts.append(
                        f'<link href="{target}">{_apply_inline(label)}</link>'
                    )
                else:
                    parts.append(_apply_inline(label))
            else:
                parts.append(token)
        elif token.startswith("**"):
            parts.append(f"<b>{_apply_inline(token[2:-2])}</b>")
        elif token.startswith("~~"):
            parts.append(f"<strike>{_apply_inline(token[2:-2])}</strike>")
        else:
            parts.append(f"<i>{_apply_inline(token[1:-1])}</i>")
        last_index = match.end()
    if last_index < len(escaped):
        parts.append(escaped[last_index:])
    return "".join(parts)


def inline_markup(text: Any) -> str:
    return _apply_inline(escape_markup(text))


def split_table_row(line: str) -> list[str]:
    return [
        cell.strip()
        for cell in line.strip().lstrip("|").rstrip("|").split("|")
    ]


def is_table_divider(line: str) -> bool:
    cells = split_table_row(line)
    return len(cells) > 1 and all(
        _TABLE_DIVIDER_CELL_PATTERN.match(cell) for cell in cells
    )


def is_section_heading(line: str) -> bool:
    return (
        len(line) <= 64
        and bool(_SECTION_HEADING_PATTERN.match(line))
        and not bool(_HR_PATTERN.match(line))
    )


def parse_markdown(text: Any) -> list[dict[str, Any]]:
    if not isinstance(text, str) or not text.strip():
        return []

    lines = re.split(r"\r?\n", text)
    blocks: list[dict[str, Any]] = []
    index = 0
    total = len(lines)

    while index < total:
        raw_line = lines[index]
        line = raw_line.strip()
        if not line:
            index += 1
            continue

        if _HR_PATTERN.match(line):
            blocks.append({"type": "hr"})
            index += 1
            continue

        if line.startswith("```"):
            code_lines: list[str] = []
            index += 1
            while index < total and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            if index < total:
                index += 1
            blocks.append({"type": "code", "text": "\n".join(code_lines)})
            continue

        next_line = lines[index + 1].strip() if index + 1 < total else ""
        if line.startswith("|") and is_table_divider(next_line):
            header = split_table_row(line)
            rows: list[list[str]] = []
            index += 2
            while index < total:
                row_line = lines[index].strip()
                if not row_line.startswith("|") or is_table_divider(row_line):
                    break
                cells = split_table_row(row_line)
                cells = cells[: len(header)] + [""] * max(
                    0, len(header) - len(cells)
                )
                rows.append(cells)
                index += 1
            blocks.append({"type": "table", "header": header, "rows": rows})
            continue

        if line.startswith(">"):
            blocks.append(
                {"type": "quote", "text": re.sub(r"^>\s?", "", line)}
            )
            index += 1
            continue

        hash_heading = _HASH_HEADING_PATTERN.match(line)
        if hash_heading:
            label = hash_heading.group(2).strip()
            if label:
                level = min(6, len(hash_heading.group(1)))
                blocks.append(
                    {"type": "heading", "level": level, "text": label}
                )
            index += 1
            continue

        if _DAY_PATTERN.match(line):
            blocks.append({"type": "heading", "level": 3, "text": line})
            index += 1
            continue

        if is_section_heading(line):
            blocks.append({"type": "heading", "level": 3, "text": line})
            index += 1
            continue

        list_item = _LIST_ITEM_PATTERN.match(line)
        if list_item:
            ordered = line[0].isdigit()
            items: list[str] = []
            while index < total:
                candidate = lines[index].strip()
                match = _LIST_ITEM_PATTERN.match(candidate)
                if not match or candidate[0].isdigit() != ordered:
                    break
                items.append(match.group(1))
                index += 1
            blocks.append(
                {"type": "list", "ordered": ordered, "items": items}
            )
            continue

        blocks.append({"type": "paragraph", "text": line})
        index += 1

    return blocks


def _table_flowable(
    block: dict[str, Any],
    styles: dict[str, Any],
    content_width: float,
) -> LongTable:
    header = block.get("header") or []
    rows = block.get("rows") or []
    column_count = len(header)
    if column_count == 0:
        return LongTable([[]])

    header_style = styles.get("table_header", styles["body"])
    cell_style = styles.get("table_cell", styles["body"])

    data: list[list[Paragraph]] = [
        [
            Paragraph(inline_markup(cell), header_style)
            for cell in header
        ]
    ]
    for row in rows:
        cells = list(row[:column_count]) + [""] * max(
            0, column_count - len(row)
        )
        data.append(
            [
                Paragraph(inline_markup(cell), cell_style)
                for cell in cells[:column_count]
            ]
        )

    column_width = max(content_width, 100.0) / column_count
    table = LongTable(
        data,
        colWidths=[column_width] * column_count,
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _HEADER_BG),
                ("GRID", (0, 0), (-1, -1), 0.4, _BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _ROW_ALT]),
            ]
        )
    )
    return table


def render_itinerary(
    text: Any,
    styles: dict[str, Any],
    content_width: float,
) -> list[Any]:
    blocks = parse_markdown(text)
    if not blocks:
        return [
            Paragraph(
                escape_markup(EMPTY_ITINERARY_TEXT),
                styles.get("empty", styles["body"]),
            )
        ]

    body_style = styles["body"]
    flowables: list[Any] = []

    for block in blocks:
        block_type = block.get("type")
        if block_type == "heading":
            level = min(4, int(block.get("level", 1)))
            style = (
                styles.get(f"heading{level}")
                or styles.get("subheading")
                or body_style
            )
            flowables.append(Paragraph(inline_markup(block["text"]), style))
        elif block_type == "paragraph":
            flowables.append(Paragraph(inline_markup(block["text"]), body_style))
        elif block_type == "list":
            ordered = bool(block.get("ordered"))
            list_style = styles.get("list", body_style)
            for position, item in enumerate(block.get("items", []), start=1):
                bullet = f"{position}." if ordered else "•"
                flowables.append(
                    Paragraph(
                        inline_markup(item),
                        list_style,
                        bulletText=bullet,
                    )
                )
        elif block_type == "quote":
            flowables.append(
                Paragraph(
                    inline_markup(block.get("text", "")),
                    styles.get("quote", body_style),
                )
            )
        elif block_type == "hr":
            flowables.append(
                HRFlowable(
                    width="100%",
                    thickness=0.6,
                    color=_BORDER_COLOR,
                    spaceBefore=4,
                    spaceAfter=8,
                )
            )
        elif block_type == "code":
            flowables.append(
                Preformatted(
                    str(block.get("text", "")),
                    styles.get("code", body_style),
                )
            )
        elif block_type == "table":
            flowables.append(_table_flowable(block, styles, content_width))
        else:
            flowables.append(
                Paragraph(inline_markup(block.get("text", "")), body_style)
            )

    return flowables
