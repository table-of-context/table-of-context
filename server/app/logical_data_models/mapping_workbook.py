"""Two text-only worksheets for one published model's physical implementations."""

from dataclasses import dataclass
from io import BytesIO
from typing import Literal

from fastapi import HTTPException
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, Cell
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from pydantic import BaseModel

from app.assets.definition_service import (
    MAX_BYTES,
    MAX_ROWS,
    WORKBOOK_ERRORS,
    open_asset_workbook,
)

HEADERS = {
    "Entities": (
        "model_code",
        "entity_code",
        "entity_name",
        "global_asset_name",
        "action",
    ),
    "Attributes": (
        "model_code",
        "entity_code",
        "attribute_code",
        "attribute_name",
        "global_asset_name",
        "action",
    ),
}
Key = tuple[str, str | None]


@dataclass
class Entry:
    # A missing Attribute code denotes an Entity only on the Entities worksheet.
    sheet: str
    row: int
    model: str
    key: Key
    target: str
    action: str
    error: str | None


class MappingExcelRow(BaseModel):
    # Show both ends of a replacement before the user authorizes it.
    sheet: str
    row: int
    concept: str
    current: str | None
    target: str | None
    result: Literal["New", "Updated", "Cleared", "Unchanged", "Unmapped", "Error"]
    error: str | None


class MappingExcelPreview(BaseModel):
    # Only a valid review with pending changes can be confirmed.
    rows: list[MappingExcelRow]
    token: str | None


def workbook(rows: dict[str, list[tuple[str, ...]]]) -> bytes:
    # Keep identifiers literal even when Excel might interpret them as formulas or numbers.
    book = Workbook()
    assert book.active is not None
    book.remove(book.active)
    for title, headers in HEADERS.items():
        sheet = book.create_sheet(title)
        sheet.freeze_panes = "C2"
        for col, header in enumerate(headers, 1):
            sheet.column_dimensions[get_column_letter(col)].width = (
                72 if header == "global_asset_name" else 26
            )
        for number, values in enumerate([headers, *rows[title]], 1):
            for col, value in enumerate(values, 1):
                if len(value) > 32767 or ILLEGAL_CHARACTERS_RE.search(value):
                    raise HTTPException(
                        422, "An identifier cannot be represented in Excel."
                    )
                cell = sheet.cell(number, col)
                assert isinstance(cell, Cell)
                cell.value = value
                cell.data_type = "s"
                cell.number_format = "@"
                # Highlight the two editable columns separately from logical reference data.
                editable = col >= len(headers) - 1
                if number == 1:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(
                        "solid", fgColor="00695C" if editable else "102B52"
                    )
                elif editable:
                    cell.fill = PatternFill("solid", fgColor="E3F5EF")
        sheet.auto_filter.ref = sheet.dimensions
    output = BytesIO()
    book.save(output)
    book.close()
    if output.tell() > MAX_BYTES:
        raise HTTPException(413, "The model exceeds the 5 MB workbook limit.")
    return output.getvalue()


def parse(content: bytes) -> list[Entry]:
    # Validate the same bounded ZIP and XML envelope used by Asset definition workbooks.
    rows: list[Entry] = []
    try:
        book = open_asset_workbook(content)
        try:
            if sorted(book.sheetnames) != sorted(HEADERS):
                raise HTTPException(
                    422, "Use the Entities and Attributes worksheets from the export."
                )
            for title, headers in HEADERS.items():
                sheet = book[title]
                sheet.reset_dimensions()
                iterator = sheet.iter_rows()
                columns = tuple(cell.value for cell in next(iterator, ()))
                if columns not in (headers, headers[:-1]):
                    raise HTTPException(
                        422, f"Restore the exported {title} column headings."
                    )
                for number, cells in enumerate(iterator, 2):
                    if number > MAX_ROWS + 1 or len(rows) >= MAX_ROWS:
                        raise HTTPException(413, "Use at most 5,000 mapping rows.")
                    if all(cell.value is None for cell in cells):
                        continue
                    # Keep exact codes and locators, including case. Never evaluate spreadsheet formulas.
                    error = None
                    if any(
                        cell.data_type in ("f", "e")
                        or (cell.value is not None and not isinstance(cell.value, str))
                        for cell in cells
                    ):
                        error = "Use literal text without formulas or Excel errors."
                    if any(cell.value is not None for cell in cells[len(columns) :]):
                        error = "Unexpected extra column."
                    values = [str(cell.value or "") for cell in cells] + [""] * len(
                        headers
                    )
                    key = (values[1], values[2] if title == "Attributes" else None)
                    target, action = values[len(headers) - 2 : len(headers)]
                    rows.append(
                        Entry(
                            title,
                            number,
                            values[0],
                            key,
                            target,
                            action.strip().upper(),
                            error,
                        )
                    )
        finally:
            book.close()
    except WORKBOOK_ERRORS as exc:
        raise HTTPException(422, "Choose a valid, unencrypted .xlsx workbook.") from exc
    if not rows:
        raise HTTPException(422, "The workbook contains no logical items.")
    return rows
