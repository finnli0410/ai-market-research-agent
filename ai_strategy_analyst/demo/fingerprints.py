"""Phrases that exist only in the offline fixture.

A live run must not contain them. The check is skipped when --demo is set,
because that mode is allowed to print the fixture.
"""
from __future__ import annotations

# Longer, fixture-specific phrases. Ordinary words such as "partnership" are not listed.
FIXTURE_PHRASES: tuple[str, ...] = (
    "Helios",
    "North Peer",
    "East Peer",
    "South Peer",
    "Uncompared Holdings",
    "specialist implementers",
    "specialist implementer",
    "Partner for distribution",
    "Acquire a distributor",
    "Defend the core offer",
    "domain implementation know-how",
    "three assured years",
    "2035 target",
    "net-zero target for 2035",
    "top customer is 28 percent",
    "28 percent of revenue",
    "depends on a 28 percent",
    "Scenario Squeeze",
    "Scenario Relief",
    "integration specialists",
    "Squeeze: substitutes",
    "early warning on the Squeeze",
)
