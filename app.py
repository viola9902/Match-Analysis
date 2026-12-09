import streamlit as st

st.set_page_config(
    page_title="AI Forecast & Match Simulator (1,000 Paths)",
    page_icon="🎯",
    layout="wide",
)

st.title("منصة محاكاة التوقع بالذكاء الاصطناعي (1,000 مسار)")
st.markdown(
    '''
    المشروع منظّم إلى وحدات مستقلة:
    - **`data/`**: جلب السجل التاريخي وإحصاءات الفرق من الإنترنت.
    - **`models/`**: محركات المحاكاة عبر **1,000 مسار** وتجميع أفضل النتائج.
    - **`ui/`**: الرسوم البيانية ونطاقات الاحتمالات والتقارير.
    - **`pages/`**: صفحات التطبيق المستقلة في القائمة الجانبية.
    '''
)

col1, col2 = st.columns(2)
with col1:
    st.info("### 📈 General Forecast\nتوقع أي رمز أو موضوع بناءً على سجله التاريخي مع رسم نطاق الاحتمالات.")
with col2:
    st.success("### ⚽ Match Predictor (English)\nتوقع المباريات (1X2، Over/Under 1.5–4.5، BTTS) مع آخر 5 مباريات وH2H.")
