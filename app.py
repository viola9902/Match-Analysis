import streamlit as st

st.set_page_config(
    page_title="AI Forecast 1,000",
    page_icon="⚽",
    layout="wide",
)

st.title("AI Forecast 1,000 — Monte Carlo Prediction Platform")
st.markdown(
    """
    Welcome to the **Monte Carlo** match prediction platform powered by **NumPy**.

    ### Available Pages:
    1. **1 Import Seasons:** Upload season `CSV` files under a league name.
    2. **General Analysis:** Overview of imported leagues, teams, and goal averages.
    3. **Match Analysis:** Select League, Home & Away teams, fetch **AVG / Last 5 / H2H**, run simulations, and save predictions to **Pending**.
    4. **3 Predictions Log:** Track `Pending` and `Finished` predictions and settle actual results.
    5. **4 Success Analysis:** Track win rate by market and total predictions by league.
    6. **5 Accumulator Slip:** Build custom accumulators (2+ legs) and auto-generate **Safe Bets** combos with **>= 65%** combined probability from `Pending` matches across all best markets.
    """
)
