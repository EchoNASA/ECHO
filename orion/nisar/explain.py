# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Physics-rule driver explainer: deterministic rules over measured dB/coherence/land-cover numbers, never an
LLM guess. Every result names the numbers it used and states what radar alone cannot decide here. Two or more
rules firing with different drivers -> "uncertain", not a confident pick.
"""
from dataclasses import dataclass, field

from orion.nisar.config import CYCLE_DB, FV_CLASSES, FV_RISE_DB, STEP_DB, COH_LOW

FOREST_CLASSES = (10, 20, 95)  # ESA WorldCover: trees, shrub, mangroves


@dataclass
class Evidence:
    d_hh: float
    d_hv: float
    worldcover: int | None = None
    water_before: bool | None = None
    water_after: bool | None = None
    coh: float | None = None
    ls_diff: float | None = None
    water_rules: bool = True  # False where radar-dark is mostly not water (config "water_rules"): no water drivers


@dataclass
class Explanation:
    driver: str
    mechanism: str
    confidence: float
    because: list = field(default_factory=list)
    cant_tell: str = ""


def _fire_rules(e: Evidence):
    fired = []
    open_water_transition = e.water_before is not None and e.water_after is not None and e.water_before != e.water_after
    if e.water_before is False and e.water_after is True:
        conf = 0.9 if e.d_hv is not None and e.d_hv <= -3 else 0.8
        fired.append(("flooding", "Smooth water reflects radar away, so the area turned dark.", conf,
                       [f"HH fell {abs(e.d_hh):.1f} dB"],
                       "Radar can't tell flood water from a filled reservoir or a wet paddy field "
                       "without the land-use context."))
    if e.water_before is True and e.water_after is False:
        fired.append(("water receding", "Water left; rough land scatters radar back again.", 0.8,
                       [f"HH rose {abs(e.d_hh):.1f} dB"],
                       "Radar can't tell a receding flood from a drained reservoir."))
    # flooded vegetation never fires alongside an open-water transition rule (that would just restate it)
    if (e.water_rules and not open_water_transition and e.worldcover in FV_CLASSES
            and e.d_hh >= FV_RISE_DB and e.d_hv < FV_RISE_DB):
        conf = 0.6 + (0.2 if e.ls_diff is not None and e.ls_diff >= STEP_DB else 0.0)
        fired.append(("flooded vegetation",
                       "Water under plants creates a double bounce (water -> stem -> radar), "
                       "brightening HH more than HV.", conf, [f"HH rose {e.d_hh:.1f} dB, HV rose only {e.d_hv:.1f} dB"],
                       "Radar can't rule out dense new growth without an optical check or an L-vs-S comparison."))
    if e.worldcover in FOREST_CLASSES and e.d_hv <= -STEP_DB:
        fired.append(("biomass loss", "Less leaves and branches means less volume scattering, so HV dropped.",
                       0.6, [f"HV fell {abs(e.d_hv):.1f} dB"],
                       "Radar can't tell logging from fire or storm damage without extra context."))
    if e.worldcover == 40 and e.d_hv >= CYCLE_DB:
        fired.append(("crop growth", "Growing crops add volume scattering, so HV rose.", 0.6,
                       [f"HV rose {e.d_hv:.1f} dB"], "Radar can't name the crop type from backscatter alone."))
    if e.worldcover == 40 and e.d_hv <= -CYCLE_DB:
        fired.append(("harvest", "Harvest removed the crop canopy, so HV fell.", 0.6,
                       [f"HV fell {abs(e.d_hv):.1f} dB"], "Radar can't tell harvest from a failed crop."))
    if e.coh is not None and e.coh < COH_LOW and abs(e.d_hh) < 1.5:
        fired.append(("surface disturbance",
                       "The surface changed in a way that scrambled the radar phase but not the brightness "
                       "(ploughing, soil moisture, small movement).", 0.4, [f"coherence {e.coh:.2f}"],
                       "Radar can't say what disturbed the surface, only that something did."))
    return fired


def explain(e: Evidence) -> Explanation:
    fired = _fire_rules(e)
    if not fired:
        return Explanation("uncertain", "", 0.0, [],
                            "No rule matched these numbers; the cause can't be determined from HH/HV alone here.")
    if len(fired) == 1:
        driver, mech, conf, because, cant_tell = fired[0]
        # Cropland (WorldCover 40) + flooded-vegetation signature, no L-vs-S check available: HH-up/HV-flat in a
        # crop field is equally consistent with a flooded paddy or with ordinary stalk growth. Abstain rather
        # than silently prefer one.
        if driver == "flooded vegetation" and e.worldcover == 40 and e.ls_diff is None:
            return Explanation("uncertain", "", 0.0, [],
                                "Could be flooded paddy or crop growth: we'd need S-band, coherence or "
                                "an optical image on this date.")
        return Explanation(driver, mech, conf, because, cant_tell)
    a, b = fired[0][0], fired[1][0]
    if {a, b} == {"flooded vegetation", "crop growth"}:
        reason = "we'd need S-band, coherence or an optical image on this date."
        return Explanation("uncertain", "", 0.0, [],
                            f"Could be flooded paddy or crop growth: {reason}")
    return Explanation("uncertain", "", 0.0, [], f"Could be {a} or {b}: the evidence doesn't clearly favour either.")
