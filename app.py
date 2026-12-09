import streamlit as st

st.set_page_config(
    page_title="AI Forecast 1,000",
    page_icon="⚽",
    layout="wide",
)

st.title("AI Forecast 1,000 — Monte Carlo Prediction Platform")
st.markdown(
    """
    مرحبًا بك في منصة المحاكاة المعتمدة على **1,000 مسار Monte Carlo** عبر **NumPy**.

    ### كيفية الاستخدام:
    1. اذهب إلى صفحة **1 Import Seasons** لرفع ملفات `CSV` للمواسم تحت اسم الدوري والضغط على **إدخال**.
    2. اذهب إلى صفحة **2 Match Predictor** واختر الدوري من القائمة المنسدلة، ثم اختر **Home** و **Away** واضغط **جلب Last 5 و H2H و AVG**، ثم شغّل **1,000 محاكاة**.
    """
)
