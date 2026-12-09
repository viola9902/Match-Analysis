import streamlit as st
from data.league_store import (
    extract_match_features,
    get_league_teams,
    list_imported_leagues,
    load_league_matches,
)
from models.match_simulator import parse_goal_list, parse_match_scores, simulate_match_1000

st.set_page_config(page_title="Match Predictor", layout="wide")
st.title("1,000 Match Monte Carlo Predictor")

leagues = list_imported_leagues()
if not leagues:
    st.warning("لا توجد دوريات مدخلة. اذهب إلى صفحة Import Seasons أولاً.")
    st.stop()

selected_league = st.selectbox("اختر الدوري", leagues)
df_league = load_league_matches(selected_league)
teams = get_league_teams(df_league)

if len(teams) < 2:
    st.error("عدد الفرق في هذا الدوري غير كافٍ.")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    home_team = st.selectbox("Home Team", teams, key="home_team_select")
with col2:
    away_choices = [t for t in teams if t != home_team]
    away_team = st.selectbox("Away Team", away_choices, key="away_team_select")

if st.button("جلب Last 5 و H2H و AVG"):
    feats = extract_match_features(df_league, home_team, away_team)
    st.session_state["h_sc_avg"] = feats["home_scored_avg"]
    st.session_state["h_co_avg"] = feats["home_conceded_avg"]
    st.session_state["a_sc_avg"] = feats["away_scored_avg"]
    st.session_state["a_co_avg"] = feats["away_conceded_avg"]
    st.session_state["h_l5_sc"] = feats["home_last5_scored"]
    st.session_state["h_l5_co"] = feats["home_last5_conceded"]
    st.session_state["a_l5_sc"] = feats["away_last5_scored"]
    st.session_state["a_l5_co"] = feats["away_last5_conceded"]
    st.session_state["h2h_txt"] = feats["h2h_text"]
    st.success("تم جلب AVG و Last 5 و H2H.")

st.subheader("Averages (AVG)")
c1, c2, c3, c4 = st.columns(4)
home_scored = c1.number_input("Home Scored Avg", value=float(st.session_state.get("h_sc_avg", 1.50)), min_value=0.10, max_value=6.00, step=0.05)
home_conceded = c2.number_input("Home Conceded Avg", value=float(st.session_state.get("h_co_avg", 1.10)), min_value=0.10, max_value=6.00, step=0.05)
away_scored = c3.number_input("Away Scored Avg", value=float(st.session_state.get("a_sc_avg", 1.40)), min_value=0.10, max_value=6.00, step=0.05)
away_conceded = c4.number_input("Away Conceded Avg", value=float(st.session_state.get("a_co_avg", 1.20)), min_value=0.10, max_value=6.00, step=0.05)

st.subheader("Last 5 (Newest Left -> Oldest Right) & H2H (Home Left - Away Right)")
h_l5_sc = st.text_input("Home Last 5 Goals Scored", value=st.session_state.get("h_l5_sc", ""))
h_l5_co = st.text_input("Home Last 5 Goals Conceded", value=st.session_state.get("h_l5_co", ""))
a_l5_sc = st.text_input("Away Last 5 Goals Scored", value=st.session_state.get("a_l5_sc", ""))
a_l5_co = st.text_input("Away Last 5 Goals Conceded", value=st.session_state.get("a_l5_co", ""))
h2h_raw = st.text_input("Past H2H Scores (e.g. 2-1, 1-2)", value=st.session_state.get("h2h_txt", ""))

if st.button("Run 1,000 Match Simulations", type="primary"):
    res = simulate_match_1000(
        home_scored=home_scored,
        home_conceded=home_conceded,
        away_scored=away_scored,
        away_conceded=away_conceded,
        home_last5_scored=parse_goal_list(h_l5_sc),
        home_last5_conceded=parse_goal_list(h_l5_co),
        away_last5_scored=parse_goal_list(a_l5_sc),
        away_last5_conceded=parse_goal_list(a_l5_co),
        h2h_scores=parse_match_scores(h2h_raw),
    )

    st.divider()
    st.subheader(f"{home_team} vs {away_team} ({selected_league})")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"{home_team} Win", f"{res['home_win_pct']:.1f}%")
    m2.metric("Draw", f"{res['draw_pct']:.1f}%")
    m3.metric(f"{away_team} Win", f"{res['away_win_pct']:.1f}%")
    m4.metric("Most Likely Score", res["most_likely_score"])

    st.write(f"**BTTS Yes:** {res['btts_yes_pct']:.1f}% | **BTTS No:** {res['btts_no_pct']:.1f}%")
    for line, probs in res["ou_lines"].items():
        st.write(f"**O/U {line}:** Over {probs['over']:.1f}% — Under {probs['under']:.1f}%")
