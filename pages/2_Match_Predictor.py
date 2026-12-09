import numpy as np
import pandas as pd
import streamlit as st
from data.web_fetcher import fetch_team_goal_stats
from models.match_simulator import parse_goal_list, parse_match_scores, simulate_match_1000

st.set_page_config(page_title="AI Match Predictor (1,000 Simulations)", page_icon="⚽", layout="wide")
st.title("⚽ AI Match Prediction Engine (1,000 Simulations)")
st.caption("Includes Season Stats, Last 5 Matches Form, and Head-to-Head (H2H) history across 1,000 Monte Carlo paths.")

with st.sidebar:
    st.header("Simulation Settings")
    home_adv = st.slider("Home Ground Advantage", 1.00, 1.35, 1.12, 0.02)
    form_weight = st.slider("Last 5 Matches Weight", 0.0, 0.60, 0.30, 0.05)
    h2h_weight = st.slider("Head-to-Head (H2H) Weight", 0.0, 0.50, 0.20, 0.05)
    top_ratio_pct = st.slider("Top Paths Selected (%)", 10, 100, 25, 5)
    manual_override = st.checkbox("Override Season Goal Averages Manually")

col1, col2 = st.columns(2)
home_team = col1.text_input("Home Team", "Real Madrid")
away_team = col2.text_input("Away Team", "Barcelona")

if manual_override:
    m1, m2, m3, m4 = st.columns(4)
    h_sc_in = m1.number_input("Home Avg Scored", 0.1, 5.0, 2.10, 0.05)
    h_co_in = m2.number_input("Home Avg Conceded", 0.1, 5.0, 0.95, 0.05)
    a_sc_in = m3.number_input("Away Avg Scored", 0.1, 5.0, 1.95, 0.05)
    a_co_in = m4.number_input("Away Avg Conceded", 0.1, 5.0, 1.10, 0.05)

st.markdown("### Last 5 Matches & Head-to-Head (H2H)")
f1, f2, f3 = st.columns(3)
h_l5_sc = f1.text_input("Home Last 5 Goals Scored", "2, 1, 3, 2, 1")
h_l5_co = f1.text_input("Home Last 5 Goals Conceded", "1, 0, 1, 1, 2")
a_l5_sc = f2.text_input("Away Last 5 Goals Scored", "3, 2, 1, 2, 2")
a_l5_co = f2.text_input("Away Last 5 Goals Conceded", "1, 1, 0, 2, 1")
h2h_in = f3.text_input("Past H2H Scores (e.g. 2-1, 1-2, 3-2)", "2-1, 1-2, 3-2, 1-1, 2-0")

if st.button("Run 1,000 Match Simulations", type="primary", use_container_width=True):
    if manual_override:
        h_sc, h_co, a_sc, a_co = h_sc_in, h_co_in, a_sc_in, a_co_in
        src_info = "Manual Season Input"
    else:
        h_sc, h_co, h_src = fetch_team_goal_stats(home_team.strip())
        a_sc, a_co, a_src = fetch_team_goal_stats(away_team.strip())
        src_info = f"{h_src} | {a_src}"

    res = simulate_match_1000(
        home_scored=h_sc,
        home_conceded=h_co,
        away_scored=a_sc,
        away_conceded=a_co,
        home_last5_scored=parse_goal_list(h_l5_sc),
        home_last5_conceded=parse_goal_list(h_l5_co),
        away_last5_scored=parse_goal_list(a_l5_sc),
        away_last5_conceded=parse_goal_list(a_l5_co),
        h2h_scores=parse_match_scores(h2h_in),
        home_advantage=home_adv,
        form_weight=form_weight,
        h2h_weight=h2h_weight,
        num_simulations=1000,
        top_ratio=top_ratio_pct / 100.0,
    )

    st.info(
        f"**Source:** {src_info} | **Top Paths:** {res['selected_paths']}/{res['total_simulations']} | "
        f"**Projected xG:** {home_team} ({res['expected_home_goals']}) vs {away_team} ({res['expected_away_goals']})"
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"{home_team} Last-5 Att/Def", f"{res['h_att_5']}x / {res['h_def_5']}x")
    k2.metric(f"{away_team} Last-5 Att/Def", f"{res['a_att_5']}x / {res['a_def_5']}x")
    k3.metric("H2H Matches Used", f"{res['h2h_count']}")
    k4.metric("Most Likely Scoreline", res["most_likely_score"], f"{res['most_likely_score_pct']:.1f}% of top paths")

    st.subheader("1. Match Result Probabilities (1X2)")
    c1, c2, c3 = st.columns(3)
    c1.metric(f"1 — {home_team} Win", f"{res['home_win_pct']:.1f}%")
    c2.metric("X — Draw", f"{res['draw_pct']:.1f}%")
    c3.metric(f"2 — {away_team} Win", f"{res['away_win_pct']:.1f}%")

    df_1x2 = pd.DataFrame(
        {
            "Outcome": [f"Home Win ({home_team})", "Draw", f"Away Win ({away_team})"],
            "Probability (%)": [round(res["home_win_pct"], 1), round(res["draw_pct"], 1), round(res["away_win_pct"], 1)],
        }
    )
    st.bar_chart(df_1x2.set_index("Outcome"))

    left, right = st.columns([1.4, 1])
    with left:
        st.subheader("2. Total Match Goals (Over / Under 1.5 – 4.5)")
        ou_rows = [
            {
                "Goal Line": f"{line} Goals",
                "Over (%)": f"{probs['over']:.1f}%",
                "Under (%)": f"{probs['under']:.1f}%",
                "Lean": f"Over {line}" if probs["over"] >= probs["under"] else f"Under {line}",
            }
            for line, probs in res["ou_lines"].items()
        ]
        st.dataframe(pd.DataFrame(ou_rows), use_container_width=True, hide_index=True)

    with right:
        st.subheader("3. Both Teams To Score (BTTS)")
        b1, b2 = st.columns(2)
        b1.metric("BTTS — Yes", f"{res['btts_yes_pct']:.1f}%")
        b2.metric("BTTS — No", f"{res['btts_no_pct']:.1f}%")
        lean = "Both Teams Likely to Score (Yes)" if res["btts_yes_pct"] >= res["btts_no_pct"] else "At Least One Clean Sheet Likely (No)"
        st.success(f"**Model Lean:** {lean}")
