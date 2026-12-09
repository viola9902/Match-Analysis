import re
import numpy as np


def parse_goal_list(raw: str) -> list[int]:
    if not raw:
        return []
    nums = [int(x) for x in re.findall(r"\d+", str(raw))]
    return nums[:5]


def parse_match_scores(raw: str) -> list[tuple[int, int]]:
    if not raw:
        return []
    pairs = re.findall(r"(\d+)\s*[-–:]\s*(\d+)", str(raw))
    return [(int(h), int(a)) for h, a in pairs[:5]]


def _compute_last5_factors(
    scored: list[int],
    conceded: list[int],
    base_scored: float,
    base_conceded: float,
) -> tuple[float, float]:
    if not scored or not conceded:
        return 1.0, 1.0

    # الأحدث على الشمال (اليسار) -> أوزان تنازلية من اليسار لليمين
    weights_template = np.array([0.35, 0.25, 0.18, 0.12, 0.10], dtype=float)

    s_recent = np.array(scored[:5], dtype=float)
    c_recent = np.array(conceded[:5], dtype=float)

    w_s = weights_template[: len(s_recent)]
    w_s = w_s / np.sum(w_s)

    w_c = weights_template[: len(c_recent)]
    w_c = w_c / np.sum(w_c)

    weighted_scored = float(np.sum(s_recent * w_s))
    weighted_conceded = float(np.sum(c_recent * w_c))

    att = float(np.clip(0.70 * (weighted_scored / max(0.3, base_scored)) + 0.30, 0.75, 1.30))
    defn = float(np.clip(0.70 * (weighted_conceded / max(0.3, base_conceded)) + 0.30, 0.75, 1.30))
    return att, defn


def _compute_h2h_factors(h2h_scores: list[tuple[int, int]]) -> tuple[float, float]:
    if not h2h_scores:
        return 1.0, 1.0
    h_vals = np.array([p[0] for p in h2h_scores], dtype=float)
    a_vals = np.array([p[1] for p in h2h_scores], dtype=float)
    w = np.linspace(1.2, 0.8, len(h2h_scores))
    w = w / np.sum(w)
    h_avg = float(np.sum(h_vals * w))
    a_avg = float(np.sum(a_vals * w))
    h_mult = float(np.clip(0.80 + 0.15 * (h_avg - a_avg), 0.80, 1.25))
    a_mult = float(np.clip(0.80 + 0.15 * (a_avg - h_avg), 0.80, 1.25))
    return h_mult, a_mult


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
    num_simulations: int = 1000,
    home_advantage: float = 1.08,
    seed: int = 42,
) -> dict:
    rng = np.random.default_rng(seed)

    h_att_f, h_def_f = _compute_last5_factors(home_last5_scored, home_last5_conceded, home_scored, home_conceded)
    a_att_f, a_def_f = _compute_last5_factors(away_last5_scored, away_last5_conceded, away_scored, away_conceded)
    h_h2h_f, a_h2h_f = _compute_h2h_factors(h2h_scores)

    lam_home = float(np.clip(home_scored * h_att_f * a_def_f * h_h2h_f * home_advantage, 0.20, 6.0))
    lam_away = float(np.clip(away_scored * a_att_f * h_def_f * a_h2h_f, 0.20, 6.0))

    home_goals = rng.poisson(lam_home, size=num_simulations)
    away_goals = rng.poisson(lam_away, size=num_simulations)

    home_wins = int(np.sum(home_goals > away_goals))
    draws = int(np.sum(home_goals == away_goals))
    away_wins = int(np.sum(home_goals < away_goals))

    score_labels = [f"{int(h)} - {int(a)}" for h, a in zip(home_goals, away_goals)]
    unique_scores, counts = np.unique(score_labels, return_counts=True)
    best_idx = int(np.argmax(counts))
    most_likely_score = str(unique_scores[best_idx])
    most_likely_score_pct = float(counts[best_idx] / num_simulations * 100.0)

    btts_yes = float(np.mean((home_goals > 0) & (away_goals > 0)) * 100.0)
    btts_no = 100.0 - btts_yes

    total_goals = home_goals + away_goals
    ou_lines = {}
    for line in [0.5, 1.5, 2.5, 3.5]:
        over_pct = float(np.mean(total_goals > line) * 100.0)
        ou_lines[line] = {"over": over_pct, "under": 100.0 - over_pct}

    return {
        "home_win_pct": home_wins / num_simulations * 100.0,
        "draw_pct": draws / num_simulations * 100.0,
        "away_win_pct": away_wins / num_simulations * 100.0,
        "most_likely_score": most_likely_score,
        "most_likely_score_pct": most_likely_score_pct,
        "btts_yes_pct": btts_yes,
        "btts_no_pct": btts_no,
        "ou_lines": ou_lines,
        "home_last5_att": h_att_f,
        "home_last5_def": h_def_f,
        "away_last5_att": a_att_f,
        "away_last5_def": a_def_f,
        "h2h_count": len(h2h_scores),
        "expected_home_goals": lam_home,
        "expected_away_goals": lam_away,
    }
