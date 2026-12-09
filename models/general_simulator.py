from concurrent.futures import ThreadPoolExecutor
import os
import numpy as np


def simulate_single_path(args):
    seed, train_series, val_series, horizon = args
    rng = np.random.default_rng(seed)

    diffs = np.diff(train_series)
    mean_drift = float(np.mean(diffs)) if len(diffs) > 0 else 0.0
    std_vol = float(np.std(diffs)) if (len(diffs) > 0 and np.std(diffs) > 0) else 1e-6

    drift_factor = float(rng.uniform(0.5, 1.5))
    vol_factor = float(rng.uniform(0.6, 1.4))
    momentum_weight = float(rng.uniform(0.0, 0.5))

    eff_drift = mean_drift * drift_factor
    eff_vol = std_vol * vol_factor

    val_preds, cur_val = [], float(train_series[-1])
    prev_ch = float(diffs[-1]) if len(diffs) > 0 else 0.0
    for _ in range(len(val_series)):
        step_ch = (
            eff_drift
            + momentum_weight * (prev_ch - mean_drift)
            + float(rng.normal(0.0, eff_vol))
        )
        cur_val += step_ch
        val_preds.append(cur_val)
        prev_ch = step_ch
    mae = float(np.mean(np.abs(np.array(val_preds) - val_series)))

    full_series = np.concatenate([train_series, val_series])
    full_diffs = np.diff(full_series)
    fut_preds, cur_fut = [], float(full_series[-1])
    prev_fch = float(full_diffs[-1]) if len(full_diffs) > 0 else 0.0
    for _ in range(horizon):
        step_ch = (
            eff_drift
            + momentum_weight * (prev_fch - mean_drift)
            + float(rng.normal(0.0, eff_vol))
        )
        cur_fut += step_ch
        fut_preds.append(cur_fut)
        prev_fch = step_ch

    return {
        "seed": seed,
        "mae": mae,
        "future_preds": np.array(fut_preds, dtype=float),
        "final_value": float(fut_preds[-1]),
    }


def run_ensemble_simulation(
    history: np.ndarray,
    num_simulations: int = 1000,
    val_size: int = 15,
    horizon: int = 7,
    top_ratio: float = 0.15,
) -> dict:
    history = np.asarray(history, dtype=float)
    if len(history) <= val_size + 5:
        val_size = max(2, len(history) // 5)

    train_series, val_series = history[:-val_size], history[-val_size:]
    tasks = [(10000 + i, train_series, val_series, horizon) for i in range(num_simulations)]

    with ThreadPoolExecutor(max_workers=min(32, os.cpu_count() or 4)) as ex:
        results = list(ex.map(simulate_single_path, tasks))

    results.sort(key=lambda r: r["mae"])
    top_k = max(1, int(num_simulations * top_ratio))
    best_paths = results[:top_k]

    errors = np.array([p["mae"] for p in best_paths], dtype=float)
    inv_errors = 1.0 / (errors + 1e-6)
    weights = inv_errors / np.sum(inv_errors)

    best_future_matrix = np.array([p["future_preds"] for p in best_paths], dtype=float)
    agg_forecast = np.average(best_future_matrix, axis=0, weights=weights)

    last_actual = float(history[-1])
    final_values = np.array([p["final_value"] for p in best_paths], dtype=float)
    up_pct = float(np.mean(final_values > last_actual) * 100.0)

    scale = float(np.std(history)) if np.std(history) > 0 else 1.0
    best_mae = float(np.mean(errors))
    conf_pct = float(np.clip((1.0 - (best_mae / (scale * 2.0))) * 100.0, 0.0, 99.9))

    return {
        "total_simulations": num_simulations,
        "selected_top_paths": top_k,
        "data_points_used": int(len(history)),
        "last_actual_value": last_actual,
        "best_avg_mae": best_mae,
        "upward_agreement_pct": up_pct,
        "estimated_confidence_pct": conf_pct,
        "aggregated_forecast": agg_forecast.tolist(),
        "best_future_matrix": best_future_matrix,
        "best_final_values": final_values,
    }
