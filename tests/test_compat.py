"""The previous package name stays importable for one release."""
from research_agent.strategy import Evidence, Indicator, hhi, score_force, value_split, vrio


def test_old_imports_still_score():
    assert hhi([50, 30, 20]) == 3800
    scored = score_force("rivalry", [Indicator("hhi", 5000, ("1",))])
    assert scored.rating == "weak" and scored.legacy_rating == "low"
    assert vrio(*[Evidence(True, "e", ("1",)) for _ in range(4)]) == "sustained competitive advantage"
    assert value_split(100, 70, 40).firm_share == 0.5
