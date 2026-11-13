# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import pytest

from orion.nisar.explain import Evidence, explain


def E(**k):
    base = dict(d_hh=0.0, d_hv=0.0, worldcover=None, water_before=None, water_after=None, coh=None, ls_diff=None)
    base.update(k)
    return Evidence(**base)


def test_new_open_water():
    x = explain(E(d_hh=-9.1, d_hv=-4.0, worldcover=30, water_before=False, water_after=True))
    assert x.driver == "flooding" and x.confidence == pytest.approx(0.9)
    assert any("9.1" in b for b in x.because) and x.cant_tell


def test_water_receding():
    x = explain(E(d_hh=9.0, worldcover=30, water_before=True, water_after=False))
    assert x.driver == "water receding" and x.cant_tell


def test_flooded_vegetation_with_lsdiff_boosts_confidence():
    a = explain(E(d_hh=5.0, d_hv=1.0, worldcover=10, water_before=False, water_after=False))
    b = explain(E(d_hh=5.0, d_hv=1.0, worldcover=10, water_before=False, water_after=False, ls_diff=6.0))
    assert a.driver == b.driver == "flooded vegetation" and b.confidence > a.confidence


def test_ambiguous_cropland_rise_abstains():
    x = explain(E(d_hh=5.0, d_hv=1.0, worldcover=40, water_before=False, water_after=False))
    assert x.driver == "uncertain" and "flooded paddy or crop growth" in x.cant_tell


def test_biomass_loss():
    assert explain(E(d_hh=-1.0, d_hv=-5.0, worldcover=10)).driver == "biomass loss"


def test_crop_growth_and_harvest():
    assert explain(E(d_hh=0.0, d_hv=4.0, worldcover=40)).driver == "crop growth"
    assert explain(E(d_hh=0.0, d_hv=-4.0, worldcover=40)).driver == "harvest"


def test_surface_disturbance_from_low_coherence():
    x = explain(E(d_hh=0.5, d_hv=0.2, worldcover=50, coh=0.2))
    assert x.driver == "surface disturbance"


def test_no_rule_abstains_with_reason():
    x = explain(E(d_hh=0.5, d_hv=0.2, worldcover=50))
    assert x.driver == "uncertain" and x.cant_tell


def test_conflicting_rules_abstain():
    x = explain(E(d_hh=-1.0, d_hv=-5.0, worldcover=10, coh=0.2))  # biomass loss + surface disturbance
    assert x.driver == "uncertain" and "Could be" in x.cant_tell
