import re
import numpy as np


def parse_match_scores(raw_text: str) -> list[tuple[int, int]]:
    return [(int(h), int(a)) for h, a in re.findall(r"\b([0-9])\s*[-–:]\s*([0-9])\b", raw_text)]


def parse_goal_list(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"\b\d+\b", text)[:5]]


def _compute_last5_factors(
    scored: list[int], conceded: list[int], base_scored: float, base_conceded: float
) -> tuple[float, float]:
    if not scored or not conceded:
        return 1.0, 1.0
    att = float(np.clip(0.70 * (np.mean(scored[-5:]) / max(0.3, base_scored)) + 0.30, 0.75, 1.30))
    defn = float(np.clip(0.70 * (np.mean(conceded[-5:]) / max(0.3, base_conceded)) + 0.30, 0.75, 1.30))
    return att, defn


def simulate_match_1000(
    home_scored: float,
    home_conceded: float,
    away_scored: float,
    away_conceded: float,
    home_last5_scored: list[int],
    home_last5_conceded: list[int],
    away_last5_scored: list[int],
    away_last5_conceded: list[int],
    h2h_scores: list[tuple[int, int]],
    home_advantage: float = 1.12,
    form_weight: float = 0.30,
    h2h_weight: float = 0.20,
    num_simulations: int = 1000,
    top_ratio: float = 0.25,
) -> dict:
    rng = np.random.default_rng(2026)

    h_att_5, h_def_5 = _compute_last5_factors(
        home_last5_scored, home_last5_conceded, home_scored, home_conceded
    )
    a_att_5, a_def_5 = _compute_last5_factors(
        away_last5_scored, away_last5_conceded, away_scored, away_conceded
    )

    adj_h_sc = home_scored * ((1.0 - form_weight) + form_weight * h_att_5)
    adj_h_co = home_conceded * ((1.0 - form_weight) + form_weight * h_def_5)
    adj_a_sc = away_scored * ((1.0 - form_weight) + form_weight * a_att_5)
    adj_a_co = away_conceded * ((1.0 - form_weight) + form_weight * a_def_5)

    lambda_home = ((adj_h_sc + adj_a_co) / 2.0) * home_advantage
    lambda_away = (adj_a_sc + adj_h_co) / 2.0

    h2h_avg_home = float(np.mean([x[0] for x in h2h_scores])) if h2h_scores else None
    h2h_avg_away = float(np.mean([x[1] for x in h2h_scores])) if h2h_scores else None

    if h2h_avg_home is not None and h2h_avg_away is not None:
        eff_h2h_w = float(np.clip(h2h_weight, 0.0, 0.5))
        lambda_home = (1.0 - eff_h2h_w) * lambda_home + eff_h2h_w * h2h_avg_home
        lambda_away = (1.0 - eff_h2h_w) * lambda_away + eff_h2h_w * h2h_avg_away

    lambda_home = max(0.15, lambda_home)
    lambda_away = max(0.15, lambda_away)

    exp_gd = lambda_home - lambda_away
    exp_total = lambda_home + lambda_away

    records = []
    for i in range(num_simulations):
        gh = int(rng.poisson(max(0.15, lambda_home * float(rng.normal(1.0, 0.15)))))
        ga = int(rng.poisson(max(0.15, lambda_away * float(rng.normal(1.0, 0.15)))))
        h2h_pen = (
            0.25 * (abs(gh - h2h_avg_home) + abs(ga - h2h_avg_away))
            if (h2h_avg_home is not None and h2h_avg_away is not None)
            else 0.0
        )
        err = abs((gh - ga) - exp_gd) + 0.20 * abs((gh + ga) - exp_total) + h2h_pen
        records.append((err, gh, ga))

    records.sort(key=lambda x: x[0])
    top_k = max(50, int(num_simulations * top_ratio))
    best = records[:top_k]

    hg = np.array([x[1] for x in best])
    ag = np.array([x[2] for x in best])
    tot = hg + ag

    ou_lines = {}
    for line in [1.5, 2.5, 3.5, 4.5]:
        over_pct = float(np.mean(tot > line) * 100.0)
        ou_lines[line] = {"over": over_pct, "under": 100.0 - over_pct}

    btts_yes = float(np.mean((hg > 0) & (ag > 0)) * 100.0)
    score_pairs, counts = np.unique(np.column_stack([hg, ag]), axis=0, return_counts=True)
    best_idx = int(np.argmax(counts))

    return {
        "selected_paths": top_k,
        "total_simulations": num_simulations,
        "expected_home_goals": round(lambda_home, 2),
        "expected_away_goals": round(lambda_away, 2),
        "h_att_5": round(h_att_5, 2),
        "h_def_5": round(h_def_5, 2),
        "a_att_5": round(a_att_5, 2),
        "a_def_5": round(a_def_5, 2),
        "h2h_count": len(h2h_scores),
        "h2h_avg_home": round(h2h_avg_home, 2) if h2h_avg_home is not None else None,
        "h2h_avg_away": round(h2h_avg_away, 2) if h2h_avg_away is not None else None,
        "home_win_pct": float(np.mean(hg > ag) * 100.0),
        "draw_pct": float(np.mean(hg == ag) * 100.0),
        "away_win_pct": float(np.mean(hg < ag) * 100.0),
        "ou_lines": ou_lines,
        "btts_yes_pct": btts_yes,
        "btts_no_pct": 100.0 - btts_yes,
        "most_likely_score": f"{score_pairs[best_idx][0]} - {score_pairs[best_idx][1]}",
        "most_likely_score_pct": float((counts[best_idx] / top_k) * 100.0),
    }
