import base64
from datetime import datetime
import json
import os
import uuid
import requests

LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "predictions_log.json")

MARKETS = [
    "1X2 (Match Result)",
    "BTTS (Both Teams To Score)",
    "Over/Under 1.5",
    "Over/Under 2.5",
    "Over/Under 3.5",
    "Exact Score (Most Likely)",
]


def _get_github_config() -> dict | None:
    try:
        import streamlit as st
        gh = st.secrets.get("github")
        if gh and gh.get("token") and gh.get("repo"):
            return {
                "token": str(gh["token"]).strip(),
                "repo": str(gh["repo"]).strip(),
                "branch": str(gh.get("branch", "main")).strip(),
                "log_path": str(gh.get("log_path", "data/predictions_log.json")).strip().lstrip("/"),
            }
    except Exception:
        pass
    return None


def _load_from_github(cfg: dict) -> list[dict] | None:
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{cfg['log_path']}"
    headers = {
        "Authorization": f"Bearer {cfg['token']}",
        "Accept": "application/vnd.github+json",
    }
    try:
        resp = requests.get(url, headers=headers, params={"ref": cfg["branch"]}, timeout=5)
        if resp.status_code == 404:
            return []
        if resp.status_code != 200:
            return None
        content_b64 = resp.json().get("content", "")
        if not content_b64:
            return []
        decoded = base64.b64decode(content_b64).decode("utf-8")
        data = json.loads(decoded)
        return data if isinstance(data, list) else []
    except Exception:
        return None


def _save_to_github(cfg: dict, records: list[dict]) -> bool:
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{cfg['log_path']}"
    headers = {
        "Authorization": f"Bearer {cfg['token']}",
        "Accept": "application/vnd.github+json",
    }
    try:
        sha = None
        get_resp = requests.get(url, headers=headers, params={"ref": cfg["branch"]}, timeout=5)
        if get_resp.status_code == 200:
            sha = get_resp.json().get("sha")

        raw_json = json.dumps(records, ensure_ascii=False, indent=2).encode("utf-8")
        payload = {
            "message": f"Update predictions log ({datetime.now().strftime('%Y-%m-%d %H:%M')})",
            "content": base64.b64encode(raw_json).decode("ascii"),
            "branch": cfg["branch"],
        }
        if sha:
            payload["sha"] = sha

        put_resp = requests.put(url, headers=headers, json=payload, timeout=5)
        return put_resp.status_code in (200, 201)
    except Exception:
        return False


def _load_local() -> list[dict]:
    if not os.path.exists(LOG_PATH):
        return []
    try:
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_local(records: list[dict]) -> None:
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def _load_all() -> list[dict]:
    cfg = _get_github_config()
    if cfg:
        gh_records = _load_from_github(cfg)
        if gh_records is not None:
            return gh_records
    return _load_local()


def _save_all(records: list[dict]) -> None:
    _save_local(records)
    cfg = _get_github_config()
    if cfg:
        _save_to_github(cfg, records)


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


def extract_pending_market_candidates(records: list[dict] | None = None) -> list[dict]:
    pending = get_predictions_by_status("Pending") if records is None else [
        r for r in records if r.get("status") == "Pending"
    ]
    candidates = []
    for item in pending:
        m = item.get("markets", {})
        match_label = f"{item['home_team']} vs {item['away_team']}"
        base_info = {
            "pred_id": item["id"],
            "match": match_label,
            "league": item.get("league", "Unknown"),
            "created_at": item.get("created_at", ""),
        }

        m_1x2 = m.get("1X2 (Match Result)", {})
        if m_1x2:
            pct_map = {
                "1 (Home)": float(m_1x2.get("home_pct", 0.0)),
                "X (Draw)": float(m_1x2.get("draw_pct", 0.0)),
                "2 (Away)": float(m_1x2.get("away_pct", 0.0)),
            }
            best_pick = m_1x2.get("pick") or max(pct_map, key=pct_map.get)
            best_prob = float(pct_map.get(best_pick, max(pct_map.values())))
            candidates.append({
                **base_info,
                "market": "1X2 (Match Result)",
                "pick": best_pick,
                "prob_pct": round(best_prob, 1),
            })

        m_btts = m.get("BTTS (Both Teams To Score)", {})
        if m_btts:
            yes_p = float(m_btts.get("yes_pct", 0.0))
            no_p = float(m_btts.get("no_pct", 0.0))
            pick = m_btts.get("pick") or ("Yes" if yes_p >= no_p else "No")
            prob = yes_p if pick == "Yes" else no_p
            candidates.append({
                **base_info,
                "market": "BTTS (Both Teams To Score)",
                "pick": pick,
                "prob_pct": round(prob, 1),
            })

        for line in ["1.5", "2.5", "3.5"]:
            m_name = f"Over/Under {line}"
            m_ou = m.get(m_name, {})
            if m_ou:
                ov_p = float(m_ou.get("over_pct", 0.0))
                un_p = float(m_ou.get("under_pct", 0.0))
                pick = m_ou.get("pick") or ("Over" if ov_p >= un_p else "Under")
                prob = ov_p if pick == "Over" else un_p
                candidates.append({
                    **base_info,
                    "market": m_name,
                    "pick": pick,
                    "prob_pct": round(prob, 1),
                })

        m_ex = m.get("Exact Score (Most Likely)", {})
        if m_ex:
            candidates.append({
                **base_info,
                "market": "Exact Score (Most Likely)",
                "pick": str(m_ex.get("pick", "")),
                "prob_pct": round(float(m_ex.get("pct", 0.0)), 1),
            })

    return candidates
