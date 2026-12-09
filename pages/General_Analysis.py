import pandas as pd
import streamlit as st
from data.league_store import get_league_teams, list_imported_leagues, load_league_matches

st.set_page_config(page_title="General Analysis", layout="wide")
st.title("General Analysis")

leagues = list_imported_leagues()
if not leagues:
    st.warning("لا توجد دوريات مدخلة بعد. اذهب إلى صفحة Import Seasons أولاً.")
    st.stop()

selected_league = st.selectbox("اختر الدوري", leagues)
df = load_league_matches(selected_league)

if df.empty:
    st.error("تعذّر قراءة مباريات صالحة لهذا الدوري.")
    st.stop()

teams = get_league_teams(df)
c1, c2, c3 = st.columns(3)
c1.metric("إجمالي المباريات", len(df))
c2.metric("عدد الفرق", len(teams))
c3.metric("متوسط الأهداف / مباراة", f"{(df['HomeGoals'] + df['AwayGoals']).mean():.2f}")

st.divider()
st.subheader("ملخص الأهداف لكل فريق")
team_rows = []
for t in teams:
    h_df = df[df["Home"] == t]
    a_df = df[df["Away"] == t]
    played = len(h_df) + len(a_df)
    gf = int(h_df["HomeGoals"].sum() + a_df["AwayGoals"].sum())
    ga = int(h_df["AwayGoals"].sum() + a_df["HomeGoals"].sum())
    team_rows.append({
        "الفريق": t,
        "المباريات": played,
        "له (GF)": gf,
        "عليه (GA)": ga,
        "الفارق": gf - ga,
        "متوسط التسجيل": round(gf / max(1, played), 2),
        "متوسط الاستقبال": round(ga / max(1, played), 2),
    })

st.dataframe(pd.DataFrame(team_rows).sort_values(by="له (GF)", ascending=False), use_container_width=True, hide_index=True)
