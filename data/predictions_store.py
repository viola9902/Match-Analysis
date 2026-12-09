from datetime import datetime
import json
import os
import uuid

LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "predictions_log.json")

MARKETS = [
    "1X2 (Match Result)",
    "BTTS (Both Teams To Score)",
    "Over/Under 1.5",
    "Over/Under 2.5",
    "Over/Under 3.5",
    "Exact Score (Most Likely)",
]


def _load_all() -> list[dict]:
    if not os.path.exists(LOG_PATH):
        return []
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save_all(records: list[dict]) -> None:
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def add_prediction(league: str, home_team: str, away_team: str, sim_res: dict) -> dict:
    probs_1x2 = {
        "1 (Home)": sim_res["home_win_pct"],
        "X (Draw)": sim_res["draw_pct"],
        "2 (Away)": sim_res["away_win_pct"],
    }
    pick_1x2 = max(probs_1x2, key=probs_1x2.get)

    pick_btts = "Yes" if sim_res["btts_yes_pct"] >= 50.0 else "No"

    ou_picks = {}
    for line in [1.5, 2.5, 3.5]:
        ou_data = sim_res["ou_lines"][line]
        ou_picks[str(line)] = {
            "pick": "Over" if ou_data["over"] >= 50.0 else "Under",
            "over_pct": round(ou_data["over"], 1),
            "under_pct": round(ou_data["under"], 1),
        }

    record = {
        "id": str(uuid.uuid4())[:8],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "status": "Pending",
        "league": league,
        "home_team": home_team,
        "away_team": away_team,
        "actual_home_goals": None,
        "actual_away_goals": None,
        "markets": {
            "1X2 (Match Result)": {
                "pick": pick_1x2,
                "home_pct": round(sim_res["home_win_pct"], 1),
                "draw_pct": round(sim_res["draw_pct"], 1),
                "away_pct": round(sim_res["away_win_pct"], 1),
                "won": None,
            },
            "BTTS (Both Teams To Score)": {
                "pick": pick_btts,
                "yes_pct": round(sim_res["btts_yes_pct"], 1),
                "no_pct": round(sim_res["btts_no_pct"], 1),
                "won": None,
            },
            "Over/Under 1.5": {**ou_picks["1.5"], "won": None},
            "Over/Under 2.5": {**ou_picks["2.5"], "won": None},
            "Over/Under 3.5": {**ou_picks["3.5"], "won": None},
            "Exact Score (Most Likely)": {
                "pick": sim_res["most_likely_score"].replace(" ", ""),
                "pct": round(sim_res["most_likely_score_pct"], 1),
                "won": None,
            },
        },
    }

    records = _load_all()
    records.insert(0, record)
    _save_all(records)
    return record


def finish_prediction(pred_id: str, actual_home: int, actual_away: int) -> bool:
    records = _load_all()
    updated = False

    for rec in records:
        if rec["id"] != pred_id:
            continue

        rec["status"] = "Finished"
        rec["actual_home_goals"] = int(actual_home)
        rec["actual_away_goals"] = int(actual_away)

        if actual_home > actual_away:
            actual_1x2 = "1 (Home)"
        elif actual_home == actual_away:
            actual_1x2 = "X (Draw)"
        else:
            actual_1x2 = "2 (Away)"
        rec["markets"]["1X2 (Match Result)"]["won"] = (
            rec["markets"]["1X2 (Match Result)"]["pick"] == actual_1x2
        )

        actual_btts = "Yes" if (actual_home > 0 and actual_away > 0) else "No"
        rec["markets"]["BTTS (Both Teams To Score)"]["won"] = (
            rec["markets"]["BTTS (Both Teams To Score)"]["pick"] == actual_btts
        )

        total = actual_home + actual_away
        for line_val, m_name in [
            (1.5, "Over/Under 1.5"),
            (2.5, "Over/Under 2.5"),
            (3.5, "Over/Under 3.5"),
        ]:
            actual_ou = "Over" if total > line_val else "Under"
            rec["markets"][m_name]["won"] = rec["markets"][m_name]["pick"] == actual_ou

        actual_score_str = f"{actual_home}-{actual_away}"
        rec["markets"]["Exact Score (Most Likely)"]["won"] = (
            rec["markets"]["Exact Score (Most Likely)"]["pick"] == actual_score_str
        )

        updated = True
        break

    if updated:
        _save_all(records)
    return updated


def delete_prediction(pred_id: str) -> None:
    records = [r for r in _load_all() if r["id"] != pred_id]
    _save_all(records)


def get_predictions_by_status(status: str | None = None) -> list[dict]:
    records = _load_all()
    if status:
        return [r for r in records if r.get("status") == status]
    return records
