import streamlit as st
from data.predictions_store import delete_prediction, finish_prediction, get_predictions_by_status

st.set_page_config(page_title="Predictions (Pending & Finished)", layout="wide")
st.title("Predictions Log — Pending & Finished")

tab_pending, tab_finished = st.tabs(["Pending", "Finished"])

with tab_pending:
    pending_list = get_predictions_by_status("Pending")
    if not pending_list:
        st.info("لا توجد توقعات معلقة (Pending) حالياً.")
    else:
        for item in pending_list:
            m = item["markets"]
            with st.expander(
                f"⏳ {item['home_team']} vs {item['away_team']} | {item['league']} ({item['created_at']})",
                expanded=True,
            ):
                c1, c2, c3, c4 = st.columns(4)
                c1.markdown(
                    f"**1X2:** 1: `{m['1X2 (Match Result)']['home_pct']}%` | "
                    f"X: `{m['1X2 (Match Result)']['draw_pct']}%` | "
                    f"2: `{m['1X2 (Match Result)']['away_pct']}%`\n\n"
                    f"التوقع: **{m['1X2 (Match Result)']['pick']}**"
                )
                c2.markdown(
                    f"**BTTS:** Yes `{m['BTTS (Both Teams To Score)']['yes_pct']}%` | "
                    f"No `{m['BTTS (Both Teams To Score)']['no_pct']}%`\n\n"
                    f"التوقع: **{m['BTTS (Both Teams To Score)']['pick']}**"
                )
                c3.markdown(
                    f"**O/U 1.5:** {m['Over/Under 1.5']['pick']} ({m['Over/Under 1.5']['over_pct']}%)\n\n"
                    f"**O/U 2.5:** {m['Over/Under 2.5']['pick']} ({m['Over/Under 2.5']['over_pct']}%)\n\n"
                    f"**O/U 3.5:** {m['Over/Under 3.5']['pick']} ({m['Over/Under 3.5']['over_pct']}%)"
                )
                c4.markdown(
                    f"**Exact Score:** `{m['Exact Score (Most Likely)']['pick']}` "
                    f"({m['Exact Score (Most Likely)']['pct']}%)"
                )

                st.divider()
                f1, f2, f3, f4 = st.columns([1, 1, 1.5, 1])
                h_act = f1.number_input(f"أهداف {item['home_team']}", min_value=0, max_value=20, value=0, key=f"h_{item['id']}")
                a_act = f2.number_input(f"أهداف {item['away_team']}", min_value=0, max_value=20, value=0, key=f"a_{item['id']}")
                if f3.button("إنهاء وتقييم النتيجة", key=f"fin_{item['id']}", type="primary"):
                    finish_prediction(item["id"], int(h_act), int(a_act))
                    st.rerun()
                if f4.button("حذف", key=f"del_p_{item['id']}"):
                    delete_prediction(item["id"])
                    st.rerun()

with tab_finished:
    finished_list = get_predictions_by_status("Finished")
    if not finished_list:
        st.info("لا توجد توقعات منتهية (Finished) بعد.")
    else:
        for item in finished_list:
            m = item["markets"]
            score_str = f"{item['actual_home_goals']} - {item['actual_away_goals']}"
            with st.expander(
                f"✅ {item['home_team']} ({score_str}) {item['away_team']} | {item['league']}",
                expanded=False,
            ):
                for market_name, m_data in m.items():
                    badge = "🟢 نجح" if m_data["won"] else "🔴 فشل"
                    st.write(f"- **{market_name}:** التوقع `{m_data['pick']}` — {badge}")

                if st.button("حذف السجل", key=f"del_f_{item['id']}"):
                    delete_prediction(item["id"])
                    st.rerun()
