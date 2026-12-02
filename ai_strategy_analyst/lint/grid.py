"""Capstone grid checks. Sessions 9 and 10 add nothing beyond this grid."""
from __future__ import annotations

from ..context import Flag

# The profile prints 20 minutes of presentation and 10 minutes of questions,
# which is the official Capstone timing. Some slides say 30 + 15; they are not used.


def grid_flags(text: str, profile: str) -> list[Flag]:
    flags = []
    required = [
        "Decision question",
        "Recommendations",
        "Verification ledger",
        "What is specific to the sector?",
    ]
    if profile == "capstone":
        required += [
            "Block 1 — Corporate",
            "Block 2 — Business",
            "Block 3 — CSR",
            "20 minutes",
            "10 minutes",
        ]
    for needle in required:
        if needle not in text:
            flags.append(Flag("grid", "error", "report", f"The report is missing '{needle}'."))
    if "Sources" not in text and "Verification ledger" not in text:
        flags.append(Flag("grid", "error", "report", "Sources are not identified."))
    return flags
