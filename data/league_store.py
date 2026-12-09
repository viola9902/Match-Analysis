import os
import re
import pandas as pd

STORE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "imported_leagues")

SCHEMA_13 = [
    "Season", "Round", "Wk", "Day", "Date", "Time",
    "Home", "Score", "Away", "Attendance", "Venue", "Referee", "Match"
]


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", name.strip(), flags=re.UNICODE)
    cleaned = re.sub(r"[-\s]+", "_", cleaned).strip("_")
    return cleaned or "league"


def _direct_csv_league_map() -> dict[str, str]:
    if not os.path.exists(STORE_DIR):
        return {}
    mapping = {}
    for fname in sorted(os.listdir(STORE_DIR)):
        fpath = os.path.join(STORE_DIR, fname)
        if os.path.isfile(fpath) and fname.lower().endswith(".csv"):
            stem = os.path.splitext(fname)[0]
            display_name = re.sub(r"[_-]+", " ", stem).strip() or stem
            mapping[display_name] = fpath
    return mapping


def save_league_csv(league_name: str, uploaded_files: list, season_label: str = "") -> tuple[int, str]:
    os.makedirs(STORE_DIR, exist_ok=True)
    league_dir = os.path.join(STORE_DIR, _slugify(league_name))
    os.makedirs(league_dir, exist_ok=True)

    meta_path = os.path.join(league_dir, "_league_name.txt")
    with open(meta_path, "w", encoding="utf-8") as f:
        f.write(league_name.strip())

    saved_rows = 0
    for idx, up_file in enumerate(uploaded_files):
        df = pd.read_csv(up_file)
        df.columns = [str(c).strip() for c in df.columns]

        if season_label.strip():
            df["Season"] = season_label.strip()
        elif "Season" not in df.columns:
            df["Season"] = f"Season_{idx + 1}"

        out_name = f"season_{idx + 1}_{re.sub(r'[^A-Za-z0-9_.-]', '_', up_file.name)}"
        df.to_csv(os.path.join(league_dir, out_name), index=False)
        saved_rows += len(df)

    return saved_rows, league_dir


def list_imported_leagues() -> list[str]:
    if not os.path.exists(STORE_DIR):
        return []
    leagues = []
    for entry in sorted(os.listdir(STORE_DIR)):
        full_path = os.path.join(STORE_DIR, entry)
        if not os.path.isdir(full_path):
            continue
        meta_path = os.path.join(full_path, "_league_name.txt")
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                leagues.append(f.read().strip() or entry)
        else:
            leagues.append(entry)

    direct_map = _direct_csv_league_map()
    for disp_name in direct_map:
        if disp_name not in leagues:
            leagues.append(disp_name)
    return leagues


def load_league_matches(league_name: str) -> pd.DataFrame:
    if not os.path.exists(STORE_DIR):
        return pd.DataFrame()

    frames = []
    league_dir = os.path.join(STORE_DIR, _slugify(league_name))
    if os.path.isdir(league_dir):
        for fname in sorted(os.listdir(league_dir)):
            if fname.lower().endswith(".csv"):
                frames.append(pd.read_csv(os.path.join(league_dir, fname)))
    else:
        for entry in sorted(os.listdir(STORE_DIR)):
            full_path = os.path.join(STORE_DIR, entry)
            if os.path.isdir(full_path):
                meta_path = os.path.join(full_path, "_league_name.txt")
                stored_title = ""
                if os.path.exists(meta_path):
                    with open(meta_path, "r", encoding="utf-8") as f:
                        stored_title = f.read().strip()
                if stored_title == league_name or entry == league_name:
                    for fname in sorted(os.listdir(full_path)):
                        if fname.lower().endswith(".csv"):
                            frames.append(pd.read_csv(os.path.join(full_path, fname)))
                    break

        if not frames:
            direct_map = _direct_csv_league_map()
            if league_name in direct_map:
                frames.append(pd.read_csv(direct_map[league_name]))

    if not frames:
        return pd.DataFrame()

    df = pd.concat(frames, ignore_index=True)
    df.columns = [str(c).strip() for c in df.columns]

    rename_map = {}
    if "Home" not in df.columns and "Home Team" in df.columns:
        rename_map["Home Team"] = "Home"
    if "Away" not in df.columns and "Away Team" in df.columns:
        rename_map["Away Team"] = "Away"
    if "Score" not in df.columns and "Result" in df.columns:
        rename_map["Result"] = "Score"
    if rename_map:
        df = df.rename(columns=rename_map)

    if "Home" not in df.columns or "Away" not in df.columns:
        return pd.DataFrame()

    if "HomeGoals" not in df.columns or "AwayGoals" not in df.columns:
        if "Score" in df.columns:
            cleaned_score = (
                df["Score"]
                .astype(str)
                .str.replace("\u2013", "-", regex=False)
                .str.replace("\u2014", "-", regex=False)
                .str.replace(":", "-", regex=False)
            )
            parsed = cleaned_score.str.extract(r"(\d+)\s*-\s*(\d+)")
            df["HomeGoals"] = pd.to_numeric(parsed[0], errors="coerce")
            df["AwayGoals"] = pd.to_numeric(parsed[1], errors="coerce")

    required = ["Home", "Away", "HomeGoals", "AwayGoals"]
    if not all(col in df.columns for col in required):
        return pd.DataFrame()

    df = df.dropna(subset=required).copy()
    df["Home"] = df["Home"].astype(str).str.strip()
    df["Away"] = df["Away"].astype(str).str.strip()
    df["HomeGoals"] = df["HomeGoals"].astype(int)
    df["AwayGoals"] = df["AwayGoals"].astype(int)

    if "Date" in df.columns:
        df["_parsed_date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y %H:%M", errors="coerce")
        if df["_parsed_date"].isna().all():
            df["_parsed_date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")

        sort_cols = ["_parsed_date"]
        if "Match Number" in df.columns:
            df["_match_num"] = pd.to_numeric(df["Match Number"], errors="coerce")
            sort_cols.append("_match_num")
        elif "Wk" in df.columns:
            df["_wk_num"] = pd.to_numeric(df["Wk"], errors="coerce")
            sort_cols.append("_wk_num")

        df = df.sort_values(by=sort_cols, ascending=False, na_position="last").reset_index(drop=True)

    return df


def get_league_teams(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return []
    return sorted(set(df["Home"].unique()).union(set(df["Away"].unique())))


def _team_averages(df: pd.DataFrame, team: str) -> tuple[float, float]:
    h_df = df[df["Home"] == team]
    a_df = df[df["Away"] == team]
    total_matches = len(h_df) + len(a_df)
    if total_matches == 0:
        return 1.30, 1.30
    scored = h_df["HomeGoals"].sum() + a_df["AwayGoals"].sum()
    conceded = h_df["AwayGoals"].sum() + a_df["HomeGoals"].sum()
    return round(float(scored / total_matches), 2), round(float(conceded / total_matches), 2)


def _team_last5(df: pd.DataFrame, team: str) -> tuple[list[int], list[int]]:
    sub = df[(df["Home"] == team) | (df["Away"] == team)].head(5)
    scored, conceded = [], []
    for _, row in sub.iterrows():
        if row["Home"] == team:
            scored.append(int(row["HomeGoals"]))
            conceded.append(int(row["AwayGoals"]))
        else:
            scored.append(int(row["AwayGoals"]))
            conceded.append(int(row["HomeGoals"]))
    return scored, conceded


def _h2h_scores(df: pd.DataFrame, home_team: str, away_team: str, limit: int = 5) -> list[str]:
    sub = df[
        ((df["Home"] == home_team) & (df["Away"] == away_team))
        | ((df["Home"] == away_team) & (df["Away"] == home_team))
    ].head(limit)

    pairs = []
    for _, row in sub.iterrows():
        if row["Home"] == home_team:
            pairs.append(f"{int(row['HomeGoals'])}-{int(row['AwayGoals'])}")
        else:
            pairs.append(f"{int(row['AwayGoals'])}-{int(row['HomeGoals'])}")
    return pairs


def extract_match_features(df: pd.DataFrame, home_team: str, away_team: str) -> dict:
    h_avg_sc, h_avg_co = _team_averages(df, home_team)
    a_avg_sc, a_avg_co = _team_averages(df, away_team)

    h_l5_sc, h_l5_co = _team_last5(df, home_team)
    a_l5_sc, a_l5_co = _team_last5(df, away_team)
    h2h = _h2h_scores(df, home_team, away_team, limit=5)

    return {
        "home_scored_avg": h_avg_sc,
        "home_conceded_avg": h_avg_co,
        "away_scored_avg": a_avg_sc,
        "away_conceded_avg": a_avg_co,
        "home_last5_scored": ", ".join(map(str, h_l5_sc)),
        "home_last5_conceded": ", ".join(map(str, h_l5_co)),
        "away_last5_scored": ", ".join(map(str, a_l5_sc)),
        "away_last5_conceded": ", ".join(map(str, a_l5_co)),
        "h2h_text": ", ".join(h2h),
        "total_matches_loaded": len(df),
    }
