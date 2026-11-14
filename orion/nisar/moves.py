# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Dance Card: classify each pixel's time series into a "move" and find the real date it happened.

Vectorized over (H, W); the only Python-level loop is over T (number of acquisition dates, a handful to a few
dozen — never the pixel grid, which can be millions of pixels for the real Nepal AOIs).
"""
import numpy as np

from orion.nisar.config import (BLOCK_PX, CYCLE_DB, MIN_OBS_MOVE, MIN_SEG, PULSE_DB, STEADY_AMP_DB, STEP_DB,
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


def _pulse_seg(T):
    """Observations needed on each side of a pulse (and used for its baseline). MIN_SEG for long series; for a
    short series (T < 2*MIN_SEG+2, e.g. 6-7 dates) it shrinks so a clear 1-2-date excursion can still sit in
    the interior with >= 2 baseline dates on each side: (T-2)//2 leaves room for a 2-date excursion."""
    return min(MIN_SEG, (T - 2) // 2)


def move_limits(n_dates):
    """Plain-language reasons why some moves cannot be detected with only `n_dates` observations ([] if none).
    Kept next to classify() so the reasons always match what it can actually do."""
    if n_dates < MIN_OBS_MOVE:
        return [f"only {n_dates} observation(s); Dance Card classification needs at least {MIN_OBS_MOVE}"]
    out = []
    if n_dates < 2 * MIN_SEG + 1:
        out.append(f"'cycle' cannot be detected with {n_dates} dates: it needs a peak with at least "
                   f"{MIN_SEG} dates on each side ({2 * MIN_SEG + 1} dates)")
    if _pulse_seg(n_dates) < MIN_SEG:
        out.append(f"with only {n_dates} dates, 'pulse' is judged against {_pulse_seg(n_dates)} baseline "
                   f"dates on each side instead of {MIN_SEG}, so it is less certain")
    return out


def classify(hh, hv, dates):
    """hh, hv: (T,H,W) dB, NaN=invalid. dates: tuple of ISO date strings, len T. Returns (codes uint8 (H,W),
    when float32 (H,W) = index into `dates` of the pixel's event date, NaN where no event). An index (not a
    day-of-year) so the date stays correct across a new year.

    Processed in row blocks of config.BLOCK_PX rows to bound memory on full-AOI cubes; every operation is
    per-pixel, so the result is identical to classifying the whole cube at once."""
    if hh.ndim != 3 or hv.shape != hh.shape or len(dates) != hh.shape[0]:
        raise ValueError("hh/hv must have matching (T,H,W) shapes and T dates")
    T, H, W = hh.shape
    codes = np.zeros((H, W), np.uint8)  # 0 = nodata / insufficient observations
    when = np.full((H, W), np.nan, np.float32)
    if T < MIN_OBS_MOVE:
        return codes, when
    block = max(int(BLOCK_PX), 1)
    for r0 in range(0, H, block):
        r1 = min(r0 + block, H)
        codes[r0:r1], when[r0:r1] = _classify_block(hh[:, r0:r1], hv[:, r0:r1])
    return codes, when


def _classify_block(hh, hv):
    T, H, W = hh.shape
    codes = np.zeros((H, W), np.uint8)
    when = np.full((H, W), np.nan, np.float32)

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
    # Needs T >= 2*MIN_SEG+1 for any candidate peak; move_limits() reports that honestly when it can't.
    for p_idx in range(MIN_SEG, T - MIN_SEG):
        before_med = _percentile(hv_med[:p_idx], 50)
        after_med = _percentile(hv_med[p_idx + 1:], 50)
        rise_before = hv_med[p_idx] - before_med >= CYCLE_DB
        rise_after = hv_med[p_idx] - after_med >= CYCLE_DB
        hit = rise_before & rise_after & ~is_cycle
        is_cycle |= hit
        cycle_k = np.where(hit, p_idx, cycle_k)
    is_cycle &= have_data & ~is_steady & ~is_step

    pulse_seg = _pulse_seg(T)
    n_edge = pulse_seg
    with np.errstate(invalid="ignore"), _quiet_nanmean():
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
    interior = (pulse_idx >= pulse_seg) & (pulse_idx <= T - 1 - pulse_seg)
    is_pulse = (have_data & ~is_steady & ~is_step & ~is_cycle & interior &
                (pulse_dep >= PULSE_DB) & (np.abs(first_mean - last_mean) < STEP_DB))

    is_irregular = have_data & ~is_steady & ~is_step & ~is_cycle & ~is_pulse

    codes[is_steady] = 1
    codes[is_pulse] = 2
    codes[is_step] = 3
    codes[is_cycle] = 4
    codes[is_irregular] = 5

    when[is_pulse] = pulse_idx[is_pulse]
    when[is_step] = np.clip(step_k, 0, T - 1)[is_step]
    when[is_cycle] = np.clip(cycle_k, 0, T - 1)[is_cycle]

    return codes, when


class _quiet_nanmean:
    """Silence numpy's "Mean of empty slice" RuntimeWarning for all-NaN (nodata) pixels; they stay code 0."""

    def __enter__(self):
        import warnings
        self._ctx = warnings.catch_warnings()
        self._ctx.__enter__()
        warnings.simplefilter("ignore", RuntimeWarning)

    def __exit__(self, *exc):
        return self._ctx.__exit__(*exc)


def classify_series(hh, hv, dates):
    """One pixel -> (move name, ISO date string or None). Thin wrapper around classify() for a single series."""
    hh_arr = np.asarray(hh, np.float32)[:, None, None]
    hv_arr = np.asarray(hv, np.float32)[:, None, None]
    codes, when = classify(hh_arr, hv_arr, tuple(dates))
    move = MOVES[int(codes[0, 0])]
    if np.isnan(when[0, 0]):
        return move, None
    return move, str(dates[int(round(float(when[0, 0])))])
