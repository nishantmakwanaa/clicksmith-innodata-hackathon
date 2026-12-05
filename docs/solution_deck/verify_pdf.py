"""Verify generated Solution Deck PDF exists, is readable, and is under 5 MB."""

from __future__ import annotations

import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = ROOT / "submission" / "ClickSmith_Solution_Deck.pdf"
MAX_BYTES = 5 * 1024 * 1024


def main() -> int:
    if not PDF_PATH.is_file():
        print(f"ERROR: PDF not found at {PDF_PATH}")
        return 1
    size = PDF_PATH.stat().st_size
    if size == 0:
        print("ERROR: PDF file is empty.")
        return 1
    if size > MAX_BYTES:
        print(f"ERROR: PDF exceeds 5 MB limit ({size} > {MAX_BYTES}).")
        return 1

    reader = PdfReader(str(PDF_PATH))
    num_pages = len(reader.pages)
    if num_pages < 10 or num_pages > 12:
        print(f"ERROR: Expected 10-12 slides, found {num_pages}.")
        return 1

    first_text = reader.pages[0].extract_text() or ""
    if "ClickSmith" not in first_text:
        print("ERROR: Selectable text check failed on slide 1.")
        return 1

    print(
        f"PDF OK: {PDF_PATH} | pages={num_pages} | size={size} bytes "
        f"({size / (1024 * 1024):.3f} MB < 5.0 MB)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
