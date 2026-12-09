from itertools import combinations
import math
import pandas as pd
import streamlit as st
from data.predictions_store import (
    MARKETS,
    extract_pending_market_candidates,
    get_predictions_by_status,
)

st.set_page_config(page_title="Accumulator Slip & Safe Bets", layout="wide")
st.title("Accumulator Slip & Safe Bets Builder")
st.caption(
    "Build a custom multi-leg accumulator (2+ selections) from Pending matches, "
    "or auto-generate Safe Bets accumulators with >= 65% combined probability across all best markets."
)

pending_records = get_predictions_by_status("Pending")
if not pending_records:
    st.warning("No pending predictions available. Save at least 2 matches to Pending from Match Analysis first.")
    st.stop()

candidates = extract_pending_market_candidates(pending_records)
df_cand = pd.DataFrame(candidates)

if df_cand.empty:
    st.warning("No valid market selections found in Pending predictions.")
    st.stop()

df_cand["label"] = (
    df_cand["match"]
    + " [" + df_cand["league"] + "] — "
    + df_cand["market"] + ": " + df_cand["pick"]
    + " (" + df_cand["prob_pct"].map(lambda x: f"{x:.1f}%") + ")"
)

tab_builder, tab_safe = st.tabs([
    "Custom Accumulator Slip (2+ Legs)",
    "Safe Bets Suggestions (>= 65% Total Probability)",
])

with tab_builder:
    st.subheader("Build Custom Accumulator Slip")
    col_f1, col_f2 = st.columns(2)
    market_filter = col_f1.multiselect(
        "Filter by Markets",
        options=MARKETS,
        default=MARKETS,
        key="acc_market_filter",
    )
    min_leg_prob = col_f2.slider(
        "Minimum Single-Leg Probability (%)",
        min_value=10,
        max_value=95,
        value=50,
        step=5,
        key="acc_min_leg_prob",
    )

    filtered_df = df_cand[
        (df_cand["market"].isin(market_filter)) & (df_cand["prob_pct"] >= min_leg_prob)
    ].sort_values(by="prob_pct", ascending=False)

    if filtered_df.empty:
        st.info("No selections match the current market/probability filter.")
    else:
        option_map = dict(zip(filtered_df["label"], filtered_df.to_dict("records")))
        selected_labels = st.multiselect(
            "Select 2 or More Events / Markets for Your Accumulator Slip",
            options=list(option_map.keys()),
            key="acc_selected_legs",
        )

        if len(selected_labels) < 2:
            st.info("Select at least 2 legs to calculate combined accumulator probability and implied fair odds.")
        else:
            selected_legs = [option_map[lbl] for lbl in selected_labels]
            unique_matches = {leg["pred_id"] for leg in selected_legs}
            if len(unique_matches) < len(selected_legs):
                st.warning(
                    "Note: You selected multiple markets from the same match. "
                    "Same-match legs are correlated, so the independent product below is an approximation."
                )

            combined_prob = math.prod(leg["prob_pct"] / 100.0 for leg in selected_legs) * 100.0
            fair_odds = (100.0 / combined_prob) if combined_prob > 0 else 0.0
            is_safe = combined_prob >= 65.0

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Legs", len(selected_legs))
            m2.metric("Combined Win Probability", f"{combined_prob:.1f}%")
            m3.metric("Implied Fair Odds", f"{fair_odds:.2f}")
            m4.metric("Safe Bet Status (>= 65%)", "SAFE (>= 65%)" if is_safe else "Below 65%")

            slip_rows = [
                {
                    "Leg": idx + 1,
                    "Match": leg["match"],
                    "League": leg["league"],
                    "Market": leg["market"],
                    "Selection": leg["pick"],
                    "Leg Probability (%)": leg["prob_pct"],
                }
                for idx, leg in enumerate(selected_legs)
            ]
            st.dataframe(pd.DataFrame(slip_rows), use_container_width=True, hide_index=True)

with tab_safe:
    st.subheader("Auto-Generated Safe Bets Accumulators (>= 65% Total Success Rate)")
    st.write(
        "Scans all **Pending** matches across every market, picks the strongest independent market per match, "
        "and finds multi-leg combinations whose **combined probability is >= 65%**."
    )

    s_col1, s_col2, s_col3 = st.columns(3)
    target_min_total = s_col1.slider(
        "Minimum Combined Slip Probability (%)",
        min_value=65,
        max_value=95,
        value=65,
        step=1,
        key="safe_min_total",
    )
    max_legs = s_col2.selectbox(
        "Maximum Legs per Slip",
        options=[2, 3, 4, 5],
        index=1,
        key="safe_max_legs",
    )
    allowed_safe_markets = s_col3.multiselect(
        "Allowed Markets for Safe Bets",
        options=MARKETS,
        default=MARKETS,
        key="safe_allowed_markets",
    )

    pool_df = df_cand[df_cand["market"].isin(allowed_safe_markets)].copy()
    if pool_df.empty:
        st.info("No pending selections in the selected markets.")
    else:
        best_per_match = (
            pool_df.sort_values(by="prob_pct", ascending=False)
            .drop_duplicates(subset=["pred_id"], keep="first")
            .to_dict("records")
        )

        st.markdown("#### Best Market Pick per Pending Match")
        best_table = pd.DataFrame([
            {
                "Match": r["match"],
                "League": r["league"],
                "Best Market": r["market"],
                "Pick": r["pick"],
                "Probability (%)": r["prob_pct"],
            }
            for r in best_per_match
        ])
        st.dataframe(best_table, use_container_width=True, hide_index=True)

        if len(best_per_match) < 2:
            st.info("At least 2 distinct Pending matches are required to form a Safe Bets accumulator slip.")
        else:
            valid_slips = []
            upper_legs = min(int(max_legs), len(best_per_match))
            for k in range(2, upper_legs + 1):
                for combo in combinations(best_per_match, k):
                    total_p = math.prod(leg["prob_pct"] / 100.0 for leg in combo) * 100.0
                    if total_p >= float(target_min_total):
                        valid_slips.append({
                            "legs_count": k,
                            "combined_prob": round(total_p, 1),
                            "fair_odds": round(100.0 / total_p, 2),
                            "legs": combo,
                        })

            valid_slips.sort(key=lambda x: (-x["combined_prob"], -x["legs_count"]))

            st.divider()
            if not valid_slips:
                st.warning(
                    f"No 2+ leg combinations currently reach >= {target_min_total}% combined probability. "
                    "Add more high-confidence Pending matches (e.g. Over/Under 1.5 or strong 1X2 favorites) to unlock Safe Bets slips."
                )
            else:
                st.success(f"Found {len(valid_slips)} Safe Bets accumulator slip(s) with >= {target_min_total}% combined probability.")
                for idx, slip in enumerate(valid_slips[:15], start=1):
                    with st.expander(
                        f"Slip #{idx} — {slip['legs_count']} Legs | Total Probability: {slip['combined_prob']:.1f}% | Fair Odds: {slip['fair_odds']:.2f}",
                        expanded=(idx <= 3),
                    ):
                        rows_s = [
                            {
                                "Leg": i + 1,
                                "Match": leg["match"],
                                "League": leg["league"],
                                "Market": leg["market"],
                                "Pick": leg["pick"],
                                "Probability (%)": leg["prob_pct"],
                            }
                            for i, leg in enumerate(slip["legs"])
                        ]
                        st.dataframe(pd.DataFrame(rows_s), use_container_width=True, hide_index=True)
