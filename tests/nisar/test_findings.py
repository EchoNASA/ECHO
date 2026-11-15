# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
from orion.nisar.findings import findings


def test_findings_peak_and_ratio():
    summary = {
        "water_km2": {"2026-07-10": 2.0, "2026-08-15": 10.0, "2026-09-08": 3.0},
        "changes": [], "n_events": 0, "moves_pct": {},
    }
    out = findings(summary)
    assert any("2026-08-15" in s and "5.0" in s for s in out)


def test_findings_moves_and_events():
    summary = {
        "water_km2": {"2026-07-10": 1.0}, "n_events": 3,
        "changes": [{"date_a": "2026-07-10", "date_b": "2026-08-15", "inc_km2": 1.2, "dec_km2": 0.3}],
        "moves_pct": {"pulse": 40.0, "steady": 60.0},
    }
    out = findings(summary)
    assert any("3" in s and "event" in s for s in out)
    assert any("40" in s and "pulse" in s for s in out)


def test_findings_empty_summary_no_crash():
    assert findings({"water_km2": {}, "n_events": 0, "moves_pct": {}, "changes": []}) == []


def test_water_sentences_are_labelled_estimates():
    for water in ({"2026-07-10": 2.0, "2026-08-15": 10.0}, {"2026-07-10": 2.0}):
        out = findings({"water_km2": water, "changes": [], "n_events": 0, "moves_pct": {}})
        assert "estimate" in out[0] and "refit" in out[0]
