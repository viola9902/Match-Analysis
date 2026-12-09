import pandas as pd
import streamlit as st
from data.predictions_store import MARKETS, get_predictions_by_status

st.set_page_config(page_title="Success Analysis", layout="wide")
st.title("Success Analysis by Market & League")

finished = get_predictions_by_status("Finished")

if not finished:
    st.warning("لا توجد مباريات منتهية (Finished) لتحليلها بعد. أدخل نتائج المباريات في صفحة Predictions Log أولاً.")
    st.stop()

available_leagues = sorted({r.get("league", "Unknown") for r in finished if r.get("league")})
league_options = ["All Leagues"] + available_leagues

col_m, col_l = st.columns(2)
selected_market = col_m.selectbox("اختر السوق (Market)", MARKETS)
selected_league = col_l.selectbox("اختر الدوري (League)", league_options)

filtered_recs = (
    finished
    if selected_league == "All Leagues"
    else [r for r in finished if r.get("league") == selected_league]
)

total_count = 0
success_count = 0
fail_count = 0
rows = []

for rec in filtered_recs:
    m_info = rec["markets"].get(selected_market)
    if not m_info or m_info["won"] is None:
        continue

    total_count += 1
    if m_info["won"]:
        success_count += 1
    else:
        fail_count += 1

    rows.append({
        "المباراة": f"{rec['home_team']} vs {rec['away_team']}",
        "الدوري": rec.get("league", "Unknown"),
        "النتيجة الفعلية": f"{rec['actual_home_goals']}-{rec['actual_away_goals']}",
        "توقع السوق": m_info["pick"],
        "الحالة": "نجح" if m_info["won"] else "فشل",
    })

if total_count == 0:
    st.info("لا توجد بيانات منتهية لهذا السوق في الاختيار الحالي.")
    st.stop()

success_rate = (success_count / total_count) * 100.0
fail_rate = (fail_count / total_count) * 100.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("إجمالي التوقعات", total_count)
c2.metric("التوقعات الناجحة", f"{success_count} ({success_rate:.1f}%)")
c3.metric("التوقعات الفاشلة", f"{fail_count} ({fail_rate:.1f}%)")
c4.metric("معدل الدقة (Win Rate)", f"{success_rate:.1f}%")

st.divider()

league_summary = []
for lg in available_leagues:
    lg_recs = [r for r in finished if r.get("league") == lg]
    lg_tot = 0
    lg_win = 0
    lg_loss = 0
    for r in lg_recs:
        m_d = r["markets"].get(selected_market)
        if m_d and m_d["won"] is not None:
            lg_tot += 1
            if m_d["won"]:
                lg_win += 1
            else:
                lg_loss += 1
    if lg_tot > 0:
        league_summary.append({
            "الدوري": lg,
            "عدد التوقعات": lg_tot,
            "ناجح": lg_win,
            "فاشل": lg_loss,
            "نسبة النجاح (%)": round((lg_win / lg_tot) * 100.0, 1),
        })

st.subheader(f"عدد التوقعات حسب كل دوري — سوق: {selected_market}")
if league_summary:
    df_league_sum = pd.DataFrame(league_summary).sort_values(by="عدد التوقعات", ascending=False)
    st.dataframe(df_league_sum, use_container_width=True, hide_index=True)

    chart_df = df_league_sum.set_index("الدوري")[["عدد التوقعات", "ناجح", "فاشل"]]
    st.bar_chart(chart_df)

st.divider()
st.subheader("سجل المباريات التفصيلي")
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
