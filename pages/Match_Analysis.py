import secrets
import streamlit as st
from data.league_store import (
    extract_match_features,
    get_league_teams,
    list_imported_leagues,
    load_league_matches,
)
from data.predictions_store import add_prediction
from models.match_simulator import (
    parse_goal_list,
    parse_match_scores,
    simulate_match_1000,
)

st.set_page_config(page_title="Match Analysis", layout="wide")
st.title("Match Analysis — Monte Carlo Simulations")

leagues = list_imported_leagues()
if not leagues:
  st.warning(
      "لا توجد دوريات مدخلة بعد. اذهب إلى صفحة Import Seasons وادخل ملفات CSV أولاً."
  )
  st.stop()

selected_league = st.selectbox("اختر الدوري (League)", leagues)
df_league = load_league_matches(selected_league)

if df_league.empty:
  st.error(
      "تعذّر استخراج مباريات صالحة لهذا الدوري. تأكد من وجود أعمدة الفرق والنتيجة في ملفات CSV."
  )
  st.stop()

teams = get_league_teams(df_league)
if len(teams) < 2:
  st.error("عدد الفرق المتاحة في هذا الدوري غير كافٍ لإجراء تحليل المباراة.")
  st.stop()

col1, col2 = st.columns(2)
with col1:
  home_team = st.selectbox("Home Team", teams, key="ma_home_team")
with col2:
  away_options = [t for t in teams if t != home_team] or teams
  away_team = st.selectbox("Away Team", away_options, key="ma_away_team")

# تهيئة مفاتيح عناصر الإدخال في session_state مرة واحدة
defaults = {
    "ma_in_h_sc_avg": 1.50,
    "ma_in_h_co_avg": 1.10,
    "ma_in_a_sc_avg": 1.40,
    "ma_in_a_co_avg": 1.20,
    "ma_in_h_l5_sc": "",
    "ma_in_h_l5_co": "",
    "ma_in_a_l5_sc": "",
    "ma_in_a_l5_co": "",
    "ma_in_h2h_txt": "",
}
for k, v in defaults.items():
  if k not in st.session_state:
    st.session_state[k] = v

match_signature = f"{selected_league}||{home_team}||{away_team}"
if st.session_state.get("ma_match_signature") != match_signature:
  st.session_state["ma_match_signature"] = match_signature
  st.session_state.pop("ma_last_res", None)

st.divider()

if st.button("Fetch Last 5, H2H & AVG"):
  feats = extract_match_features(df_league, home_team, away_team)
  st.session_state["ma_in_h_sc_avg"] = float(feats["home_scored_avg"])
  st.session_state["ma_in_h_co_avg"] = float(feats["home_conceded_avg"])
  st.session_state["ma_in_a_sc_avg"] = float(feats["away_scored_avg"])
  st.session_state["ma_in_a_co_avg"] = float(feats["away_conceded_avg"])
  st.session_state["ma_in_h_l5_sc"] = feats["home_last5_scored"]
  st.session_state["ma_in_h_l5_co"] = feats["home_last5_conceded"]
  st.session_state["ma_in_a_l5_sc"] = feats["away_last5_scored"]
  st.session_state["ma_in_a_l5_co"] = feats["away_last5_conceded"]
  st.session_state["ma_in_h2h_txt"] = feats["h2h_text"]
  st.success(
      f"Fetched from {feats['total_matches_loaded']} matches | "
      f"H2H: {feats['h2h_text'] or 'None'} | "
      f"{home_team} L5 Scored: {feats['home_last5_scored'] or 'None'} | "
      f"{away_team} L5 Scored: {feats['away_last5_scored'] or 'None'}"
  )

st.subheader("Season Averages (AVG)")
c1, c2, c3, c4 = st.columns(4)
home_scored = c1.number_input(
    "Home Scored Avg",
    min_value=0.0,
    max_value=10.0,
    step=0.01,
    key="ma_in_h_sc_avg",
)
home_conceded = c2.number_input(
    "Home Conceded Avg",
    min_value=0.0,
    max_value=10.0,
    step=0.01,
    key="ma_in_h_co_avg",
)
away_scored = c3.number_input(
    "Away Scored Avg",
    min_value=0.0,
    max_value=10.0,
    step=0.01,
    key="ma_in_a_sc_avg",
)
away_conceded = c4.number_input(
    "Away Conceded Avg",
    min_value=0.0,
    max_value=10.0,
    step=0.01,
    key="ma_in_a_co_avg",
)

st.subheader(
    "Last 5 Matches (Newest Left -> Oldest Right) & H2H (Home Left - Away Right)"
)
l5_c1, l5_c2 = st.columns(2)
with l5_c1:
  h_l5_sc = st.text_input(
      "Home Last 5 Goals Scored",
      placeholder="e.g. 2, 1, 3, 0, 1",
      key="ma_in_h_l5_sc",
  )
  h_l5_co = st.text_input(
      "Home Last 5 Goals Conceded",
      placeholder="e.g. 1, 0, 2, 1, 1",
      key="ma_in_h_l5_co",
  )
with l5_c2:
  a_l5_sc = st.text_input(
      "Away Last 5 Goals Scored",
      placeholder="e.g. 3, 2, 1, 2, 0",
      key="ma_in_a_l5_sc",
  )
  a_l5_co = st.text_input(
      "Away Last 5 Goals Conceded",
      placeholder="e.g. 0, 1, 1, 2, 1",
      key="ma_in_a_l5_co",
  )

h2h_raw = st.text_input(
    "Past H2H Scores (Home on Left - Away on Right)",
    placeholder="e.g. 2-1, 1-1, 0-2",
    key="ma_in_h2h_txt",
)

with st.expander("إعدادات المحاكاة المتقدمة (Simulation Settings)", expanded=False):
  s_col1, s_col2 = st.columns(2)
  num_sims = s_col1.number_input(
      "Number of Simulations",
      min_value=500,
      max_value=20000,
      value=1000,
      step=500,
      key="ma_num_sims",
  )
  home_adv = s_col2.number_input(
      "Home Advantage Factor",
      min_value=0.80,
      max_value=1.50,
      value=1.08,
      step=0.01,
      key="ma_home_adv",
  )

if st.button(f"Run {int(num_sims):,} Match Simulations", type="primary"):
  auto_seed = secrets.randbelow(1_000_000) + 1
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
      num_simulations=int(num_sims),
      home_advantage=float(home_adv),
      seed=auto_seed,
  )
  st.session_state["ma_last_res"] = res

res = st.session_state.get("ma_last_res")
if res:
  st.divider()
  st.subheader(f"نتائج تحليل المباراة: {home_team} vs {away_team}")
  st.caption(
      f"الدوري: {selected_league} | معاملات آخر 5 ({home_team}): "
      f"{res['home_last5_att']:.2f}x هجوم / {res['home_last5_def']:.2f}x دفاع | "
      f"معاملات آخر 5 ({away_team}): {res['away_last5_att']:.2f}x هجوم / {res['away_last5_def']:.2f}x دفاع | "
      f"مواجهات H2H المستخدمة: {res['h2h_count']}"
  )

  m1, m2, m3, m4 = st.columns(4)
  m1.metric(f"1 — {home_team} Win", f"{res['home_win_pct']:.1f}%")
  m2.metric("X — Draw", f"{res['draw_pct']:.1f}%")
  m3.metric(f"2 — {away_team} Win", f"{res['away_win_pct']:.1f}%")
  m4.metric(
      "Most Likely Scoreline",
      res["most_likely_score"],
      f"{res['most_likely_score_pct']:.1f}% of paths",
  )

  st.divider()
  b_col1, b_col2 = st.columns(2)
  with b_col1:
    st.markdown("### Both Teams To Score (BTTS)")
    st.write(
        f"- **BTTS Yes:** `{res['btts_yes_pct']:.1f}%`\n"
        f"- **BTTS No:** `{res['btts_no_pct']:.1f}%`"
    )
    st.markdown("### Expected Goals (xG)")
    st.write(
        f"- **{home_team} Expected Goals:** `{res['expected_home_goals']:.2f}`\n"
        f"- **{away_team} Expected Goals:** `{res['expected_away_goals']:.2f}`"
    )

  with b_col2:
    st.markdown("### Over / Under Markets")
    for line, probs in res["ou_lines"].items():
      st.write(
          f"- **O/U {line}:** Over `{probs['over']:.1f}%` — Under `{probs['under']:.1f}%`"
      )

  st.divider()
  if st.button(
      "Save Prediction to Pending", type="secondary", key="ma_save_pending_btn"
  ):
    saved = add_prediction(
        league=selected_league,
        home_team=home_team,
        away_team=away_team,
        sim_res=res,
    )
    st.success(
        f"تم حفظ توقع **{home_team} vs {away_team}** في قائمة **Pending** "
        f"(رقم السجل: `{saved['id']}`). يمكنك متابعته وتقييم نتيجته في صفحة Predictions Log."
    )
