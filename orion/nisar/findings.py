# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Turn a built AOI's summary.json into plain-language findings sentences, for the Story tab and the submission
write-up. Never invents a number that isn't already in the summary."""
import statistics


def _outlier_dates(series: dict) -> list:
    """Dates whose value sits > 2 standard deviations from the series mean. Needs >= 3 points to mean anything."""
    if len(series) < 3:
        return []
    vals = list(series.values())
    mean, stdev = statistics.mean(vals), statistics.pstdev(vals)
    if stdev == 0:
        return []
    return [d for d, v in series.items() if abs(v - mean) / stdev > 2]


def findings(summary: dict) -> list:
    out = []
    water = summary.get("water_km2") or {}
    if water:
        peak_date = max(water, key=water.get)
        peak = water[peak_date]
        low_date = min(water, key=water.get)
        low = water[low_date]
        # Water areas come from a threshold refit on each date (Otsu), so they are estimates and say so.
        refit = "the water threshold is refit for each date"
        if low > 0 and peak_date != low_date:
            out.append(f"Open water peaked on {peak_date} at about {peak:.1f} km² (estimate), "
                        f"roughly {peak / low:.1f}× the level on {low_date} ({low:.1f} km², estimate; "
                        f"{refit}).")
        else:
            out.append(f"Open water peaked on {peak_date} at about {peak:.1f} km² (estimate; {refit}).")

    n_events = summary.get("n_events") or 0
    if n_events:
        out.append(f"{n_events} distinct change event{'s' if n_events != 1 else ''} were detected "
                    f"(≥ 1 ha each) across the series.")

    moves = summary.get("moves_pct") or {}
    if moves:
        ranked = sorted(moves.items(), key=lambda kv: -kv[1])
        parts = ", ".join(f"{pct:.0f}% {name}" for name, pct in ranked if pct > 0)
        if parts:
            out.append(f"Per-pixel moves across the series: {parts}.")

    changes = summary.get("changes") or []
    if changes:
        biggest = max(changes, key=lambda c: c["inc_km2"] + c["dec_km2"])
        out.append(f"The largest single change was between {biggest['date_a']} and {biggest['date_b']}: "
                    f"{biggest['inc_km2']:.2f} km² brighter, {biggest['dec_km2']:.2f} km² darker.")

    for label, key in (("HH", "hh_db_mean"), ("HV", "hv_db_mean")):
        series = summary.get(key) or {}
        outliers = _outlier_dates(series)
        if outliers:
            out.append(f"{label} backscatter brightness is otherwise steady across the series but stands out "
                        f"(> 2σ from the mean) on {', '.join(sorted(outliers))}.")

    fv = summary.get("fv_km2") or {}
    if fv:
        peak_date = max(fv, key=fv.get)
        peak = fv[peak_date]
        if peak > 0:
            dry_ref = (summary.get("provenance") or {}).get("fv_dry_ref")
            ref_note = f" vs. {dry_ref} (this cohort's driest date, used as a stand-in reference)" if dry_ref else ""
            out.append(f"Flooded vegetation (standing water under tree/crop canopy, detected by HH rising while "
                        f"HV stays flat) peaked on {peak_date} at {peak:.2f} km²{ref_note}.")

    melt = summary.get("melt_km2") or {}
    if melt and max(melt.values()) > 0:
        peak_date = max(melt, key=melt.get)
        out.append(f"Wet snow (meltwater in the snowpack, HH >= 3 dB below dry winter snow) peaked at about "
                   f"{melt[peak_date]:.1f} km² on {peak_date} (estimate); refrozen snow returns to the dry level.")
    burn = summary.get("burn_km2") or {}
    if burn:
        peak_date = max(burn, key=burn.get)
        peak = burn[peak_date]
        if peak > 0:
            base = (summary.get("provenance") or {}).get("burn_base_date")
            base_note = f" vs. {base} (the cohort's earliest pass)" if base else ""
            out.append(f"Possible burn scar / biomass loss (HV dropped, meaning less leaf/branch volume "
                        f"scattering than before) covered about {peak:.2f} km² by {peak_date}{base_note} -- "
                        f"radar alone can't rule out logging or storm damage without land-cover context.")

    return out


def narrative(summary: dict) -> str:
    """One synthesized paragraph combining every layer's findings into a single read — not a score or a table,
    just the findings() sentences joined in plain prose, plus an honest note when a layer has nothing to say."""
    sentences = findings(summary)
    if not sentences:
        return f"No findings could be computed for {summary.get('aoi', 'this AOI')} from the available data."
    missing = []
    if not summary.get("fv_km2"):
        missing.append("flooded vegetation (no WorldCover layer, or no detections)")
    if not summary.get("moves_pct"):
        missing.append("Dance Card movement classification (too few observations)")
    body = " ".join(sentences)
    if missing:
        body += f" Not computed for this AOI: {', '.join(missing)}."
    return body
