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

    ### الصفحات المتاحة:
    1. **1 Import Seasons:** رفع ملفات `CSV` للمواسم تحت اسم الدوري والضغط على **إدخال**.
    2. **General Analysis:** تحليل عام للدوريات والفرق والمباريات.
    3. **Match Analysis:** اختيار الدوري و **Home** و **Away**، وجلب **AVG** و **Last 5** و **H2H**، وتشغيل المحاكاة وحفظ التوقع في **Pending**.
    4. **3 Predictions Log:** متابعة التوقعات المعلقة (`Pending`) والمنتهية (`Finished`) وإدخال النتائج الفعلية.
    5. **4 Success Analysis:** تحليل نسبة النجاح والفشل حسب كل سوق وعدد التوقعات حسب كل دوري.
    """
)
