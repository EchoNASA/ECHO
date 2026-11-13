# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Dance Card: classify each pixel's time series into a "move" and find the real date it happened.

Vectorized over (H, W); the only Python-level loop is over T (number of acquisition dates, a handful to a few
dozen — never the pixel grid, which can be millions of pixels for the real Nepal AOIs).
"""
import numpy as np

from orion.nisar.config import (CYCLE_DB, MIN_OBS_MOVE, MIN_SEG, PULSE_DB, STEADY_AMP_DB, STEP_DB,
                                 STEP_NOISE_RATIO)

MOVES = ("nodata", "steady", "pulse", "step", "cycle", "irregular")


def _best_split(cube):
    """cube: (T,H,W) dB, NaN=invalid. Returns (k, delta, resid) per pixel for the split [:k]/[k:] maximizing
    |mean(after)-mean(before)|, both segments >= MIN_SEG valid obs. k=-1 where no valid split exists."""
    T, H, W = cube.shape
    finite = np.isfinite(cube)
    vals = np.where(finite, cube, 0.0)
    cumsum = np.cumsum(vals, axis=0)
    cumcnt = np.cumsum(finite, axis=0)
    cumsumsq = np.cumsum(vals * vals, axis=0)
    total_sum, total_cnt, total_sumsq = cumsum[-1], cumcnt[-1], cumsumsq[-1]

    best_delta = np.zeros((H, W), np.float32)
    best_resid = np.full((H, W), np.inf, np.float32)
    best_k = np.full((H, W), -1, np.int16)
    for k in range(MIN_SEG, T - MIN_SEG + 1):
        cnt_b, sum_b, sumsq_b = cumcnt[k - 1], cumsum[k - 1], cumsumsq[k - 1]
        cnt_a, sum_a, sumsq_a = total_cnt - cnt_b, total_sum - sum_b, total_sumsq - sumsq_b
        ok = (cnt_b >= MIN_SEG) & (cnt_a >= MIN_SEG)
        mean_b = sum_b / np.maximum(cnt_b, 1)
        mean_a = sum_a / np.maximum(cnt_a, 1)
        var_b = np.maximum(sumsq_b / np.maximum(cnt_b, 1) - mean_b ** 2, 0)
        var_a = np.maximum(sumsq_a / np.maximum(cnt_a, 1) - mean_a ** 2, 0)
        pooled_std = np.sqrt((var_b * cnt_b + var_a * cnt_a) / np.maximum(cnt_b + cnt_a, 1))
        delta = mean_a - mean_b
        better = ok & (np.abs(delta) > np.abs(best_delta))
        best_delta = np.where(better, delta, best_delta)
        best_resid = np.where(better, pooled_std, best_resid)
        best_k = np.where(better, k, best_k)
    return best_k, best_delta, best_resid


def _running_median3(cube):
    """3-point running median along axis 0 (T), edges kept as-is."""
    T = cube.shape[0]
    if T < 3:
        return cube.copy()
    out = cube.copy()
    stacked = np.stack([cube[0:T - 2], cube[1:T - 1], cube[2:T]])
    out[1:T - 1] = np.median(stacked, axis=0)
    return out


def _percentile(cube, q):
    """Vectorized linear nanpercentile along short time axes (no per-pixel Python calls)."""
    values = np.sort(np.where(np.isfinite(cube), cube, np.nan), axis=0)
    count = np.isfinite(values).sum(axis=0)
    position = np.maximum(count - 1, 0) * (q / 100.0)
    lo = np.floor(position).astype(np.intp)
    hi = np.ceil(position).astype(np.intp)
    lower = np.take_along_axis(values, lo[None], axis=0)[0]
    upper = np.take_along_axis(values, hi[None], axis=0)[0]
    return lower + (upper - lower) * (position - lo)


def classify(hh, hv, dates):
    """hh, hv: (T,H,W) dB, NaN=invalid. dates: tuple of ISO date strings, len T. Returns (codes uint8 (H,W),
    when_doy float32 (H,W) day-of-year of the pixel's event date, NaN where no event)."""
    import datetime

    if hh.ndim != 3 or hv.shape != hh.shape or len(dates) != hh.shape[0]:
        raise ValueError("hh/hv must have matching (T,H,W) shapes and T dates")
    T, H, W = hh.shape
    codes = np.zeros((H, W), np.uint8)  # 0 = nodata / insufficient observations
    when = np.full((H, W), np.nan, np.float32)
    if T < MIN_OBS_MOVE:
        return codes, when

    n_valid = np.isfinite(hh).sum(0)
    have_data = n_valid >= MIN_OBS_MOVE
    if not have_data.any():
        return codes, when

    amp = np.maximum(_percentile(hh, 95) - _percentile(hh, 5),
                     _percentile(hv, 95) - _percentile(hv, 5))
    is_steady = have_data & (amp < STEADY_AMP_DB)

    k_hh, d_hh, r_hh = _best_split(hh)
    k_hv, d_hv, r_hv = _best_split(hv)
    use_hh = np.abs(d_hh) >= np.abs(d_hv)
    step_k = np.where(use_hh, k_hh, k_hv)
    step_delta = np.where(use_hh, d_hh, d_hv)
    step_resid = np.where(use_hh, r_hh, r_hv)
    is_step = (have_data & ~is_steady & (step_k >= 0) &
               (np.abs(step_delta) >= STEP_DB) & (step_resid <= np.abs(step_delta) / STEP_NOISE_RATIO))

    hv_med = _running_median3(hv)
    is_cycle = np.zeros((H, W), bool)
    cycle_k = np.full((H, W), -1, np.int16)
    for p_idx in range(MIN_SEG, T - MIN_SEG):
        before_med = _percentile(hv_med[:p_idx], 50)
        after_med = _percentile(hv_med[p_idx + 1:], 50)
        rise_before = hv_med[p_idx] - before_med >= CYCLE_DB
        rise_after = hv_med[p_idx] - after_med >= CYCLE_DB
        hit = rise_before & rise_after & ~is_cycle
        is_cycle |= hit
        cycle_k = np.where(hit, p_idx, cycle_k)
    is_cycle &= have_data & ~is_steady & ~is_step

    n_edge = min(3, T // 2) or 1
    first_mean = np.nanmean(hh[:n_edge], axis=0)
    last_mean = np.nanmean(hh[-n_edge:], axis=0)
    # All-invalid pixels remain code 0; unlike nanargmin/nanargmax these do not raise for them.
    hh_min_idx = np.argmin(np.where(np.isfinite(hh), hh, np.inf), axis=0)
    hh_max_idx = np.argmax(np.where(np.isfinite(hh), hh, -np.inf), axis=0)
    rows, cols = np.indices((H, W))
    min_val = hh[hh_min_idx, rows, cols]
    max_val = hh[hh_max_idx, rows, cols]
    med_edges = (first_mean + last_mean) / 2
    dep_min, dep_max = med_edges - min_val, max_val - med_edges
    use_min = dep_min >= dep_max
    pulse_idx = np.where(use_min, hh_min_idx, hh_max_idx)
    pulse_dep = np.where(use_min, dep_min, dep_max)
    interior = (pulse_idx >= MIN_SEG) & (pulse_idx <= T - 1 - MIN_SEG)
    is_pulse = (have_data & ~is_steady & ~is_step & ~is_cycle & interior &
                (pulse_dep >= PULSE_DB) & (np.abs(first_mean - last_mean) < STEP_DB))

    is_irregular = have_data & ~is_steady & ~is_step & ~is_cycle & ~is_pulse

    doy = np.array([datetime.date.fromisoformat(d).timetuple().tm_yday for d in dates], np.float32)

    codes[is_steady] = 1
    codes[is_pulse] = 2
    codes[is_step] = 3
    codes[is_cycle] = 4
    codes[is_irregular] = 5

    when[is_pulse] = doy[pulse_idx[is_pulse]]
    step_k_clamped = np.clip(step_k, 0, T - 1)
    when[is_step] = doy[step_k_clamped[is_step]]
    cycle_k_clamped = np.clip(cycle_k, 0, T - 1)
    when[is_cycle] = doy[cycle_k_clamped[is_cycle]]

    return codes, when


def classify_series(hh, hv, dates):
    """One pixel -> (move name, ISO date string or None). Thin wrapper around classify() for a single series."""
    hh_arr = np.asarray(hh, np.float32)[:, None, None]
    hv_arr = np.asarray(hv, np.float32)[:, None, None]
    codes, when = classify(hh_arr, hv_arr, tuple(dates))
    move = MOVES[int(codes[0, 0])]
    if np.isnan(when[0, 0]):
        return move, None
    doy = int(round(float(when[0, 0])))
    year = int(dates[0][:4])
    event_date = (np.datetime64(f"{year}-01-01") + np.timedelta64(doy - 1, "D"))
    return move, str(event_date)
