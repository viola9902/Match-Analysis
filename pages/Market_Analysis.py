import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from data.web_fetcher import fetch_history_from_web
from models.general_simulator import run_ensemble_simulation
from ui.charts_and_reports import format_user_report, plot_simulation_forecast

st.set_page_config(page_title="General Forecast (1,000 Paths)", page_icon="📈", layout="wide")
st.title("التوقع العام عبر 1,000 مسار محاكاة")

with st.sidebar:
    st.header("إعدادات المحاكاة")
    period = st.selectbox("الفترة التاريخية", ["6mo", "1y", "2y", "5y"], index=1)
    horizon = st.slider("عدد الخطوات المستقبلية", 3, 30, 7)
    top_ratio = st.slider("نسبة أفضل المسارات المجمّعة (%)", 5, 50, 15, step=5) / 100.0

query = st.text_input("الرمز أو الموضوع للتوقع", value="BTC-USD")

if st.button("تشغيل المحاكاة", type="primary", use_container_width=True) and query.strip():
    with st.spinner("جاري جلب السجل التاريخي وتشغيل 1,000 مسار..."):
        hist, src = fetch_history_from_web(query.strip(), period=period)
        summary = run_ensemble_simulation(
            history=hist, num_simulations=1000, horizon=horizon, top_ratio=top_ratio
        )

    if "Fallback" in src:
        st.warning(f"تنبيه البيانات: {src}")
    else:
        st.info(f"**المصدر:** {src} | **عدد النقاط:** {summary['data_points_used']}")

    last_val = summary["last_actual_value"]
    final_val = summary["aggregated_forecast"][-1]
    pct = ((final_val - last_val) / abs(last_val) * 100.0) if last_val else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("آخر قيمة تاريخية", f"{last_val:.2f}")
    m2.metric("التوقع النهائي المرجّح", f"{final_val:.2f}", f"{pct:+.2f}%")
    m3.metric("نسبة اتفاق الأفضل على الصعود", f"{summary['upward_agreement_pct']:.1f}%")
    m4.metric("مستوى الثقة التقديري", f"{summary['estimated_confidence_pct']:.1f}%")

    best_final = summary["best_final_values"]
    p10, p50, p90 = np.percentile(best_final, [10, 50, 90])
    c1, c2, c3 = st.columns(3)
    c1.write(f"**حد حذر (10%):** `{p10:.2f}`")
    c2.write(f"**الوسيط (50%):** `{p50:.2f}`")
    c3.write(f"**حد مرتفع (90%):** `{p90:.2f}`")

    fig = plot_simulation_forecast(
        query=query.strip(),
        history=hist,
        aggregated_forecast=np.array(summary["aggregated_forecast"]),
        best_future_matrix=summary["best_future_matrix"],
        upward_agreement_pct=summary["upward_agreement_pct"],
        estimated_confidence_pct=summary["estimated_confidence_pct"],
    )
    st.pyplot(fig)
    plt.close(fig)

    st.dataframe(
        [{"Step": i + 1, "Forecast": round(v, 2)} for i, v in enumerate(summary["aggregated_forecast"])],
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("عرض التقرير النصي"):
        st.code(format_user_report(query.strip(), src, summary, best_final))
