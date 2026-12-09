import streamlit as st
from data.league_store import list_imported_leagues, load_league_matches, save_league_csv

st.set_page_config(page_title="Import Seasons", layout="wide")
st.title("Import League Seasons (CSV)")

league_name = st.text_input("اسم الدوري (League Name)", placeholder="مثال: Egyptian Premier League")
season_label = st.text_input("اسم الموسم اختياري (Season)", placeholder="مثال: 2025/2026")

uploaded_files = st.file_uploader(
    "اختر ملفات CSV للمواسم",
    type=["csv"],
    accept_multiple_files=True,
)

if st.button("إدخال", type="primary"):
    if not league_name.strip():
        st.error("من فضلك أدخل اسم الدوري.")
    elif not uploaded_files:
        st.error("من فضلك اختر ملف CSV واحداً على الأقل.")
    else:
        rows_count, _ = save_league_csv(league_name, uploaded_files, season_label)
        st.success(f"تم إدخال {rows_count} مباراة بنجاح تحت دوري: {league_name.strip()}")

st.divider()
st.subheader("الدوريات المتاحة")
leagues = list_imported_leagues()
if not leagues:
    st.info("لا توجد دوريات مدخلة بعد.")
else:
    for lg in leagues:
        df_lg = load_league_matches(lg)
        st.write(f"- **{lg}** ({len(df_lg)} مباراة)")
