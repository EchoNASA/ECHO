# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Turn a built AOI's summary.json into plain-language findings sentences, for the Story tab and the submission
write-up. Never invents a number that isn't already in the summary."""


def findings(summary: dict) -> list:
    out = []
    water = summary.get("water_km2") or {}
    if water:
        peak_date = max(water, key=water.get)
        peak = water[peak_date]
        low_date = min(water, key=water.get)
        low = water[low_date]
        if low > 0 and peak_date != low_date:
            out.append(f"Open water peaked on {peak_date} at {peak:.1f} km², "
                        f"{peak / low:.1f}× the level on {low_date} ({low:.1f} km²).")
        else:
            out.append(f"Open water peaked on {peak_date} at {peak:.1f} km².")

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

    return out
