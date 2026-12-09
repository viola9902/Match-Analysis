import matplotlib.pyplot as plt
import numpy as np


def format_user_report(
    query: str, source_info: str, summary: dict, best_final_values: np.ndarray
) -> str:
    last_val = summary["last_actual_value"]
    final_forecast = summary["aggregated_forecast"][-1]
    pct_change = (
        ((final_forecast - last_val) / abs(last_val) * 100.0)
        if last_val != 0
        else 0.0
    )
    up_pct = summary["upward_agreement_pct"]
    down_pct = 100.0 - up_pct
    conf_pct = summary["estimated_confidence_pct"]

    p10 = float(np.percentile(best_final_values, 10))
    p50 = float(np.percentile(best_final_values, 50))
    p90 = float(np.percentile(best_final_values, 90))
    sign = "+" if pct_change >= 0 else ""

    return (
        f"Topic/Symbol: {query}\n"
        f"Source: {source_info} ({summary['data_points_used']} pts)\n"
        f"Upward Agreement: {up_pct:.1f}% | Downward Agreement: {down_pct:.1f}%\n"
        f"Last Actual: {last_val:.2f} | Weighted Forecast: {final_forecast:.2f} ({sign}{pct_change:.2f}%)\n"
        f"Probability Band (10% - 90%): {p10:.2f} to {p90:.2f} (Median: {p50:.2f})\n"
        f"Estimated Confidence: {conf_pct:.1f}% | Top Paths: {summary['selected_top_paths']}/{summary['total_simulations']}"
    )


def plot_simulation_forecast(
    query: str,
    history: np.ndarray,
    aggregated_forecast: np.ndarray,
    best_future_matrix: np.ndarray,
    upward_agreement_pct: float,
    estimated_confidence_pct: float,
):
    x_hist = np.arange(len(history))
    x_future = np.arange(len(history) - 1, len(history) + len(aggregated_forecast))

    f_anchor = np.concatenate([[history[-1]], aggregated_forecast])
    m_anchor = np.column_stack(
        [np.full(len(best_future_matrix), history[-1]), best_future_matrix]
    )

    p10 = np.percentile(m_anchor, 10, axis=0)
    p50 = np.percentile(m_anchor, 50, axis=0)
    p90 = np.percentile(m_anchor, 90, axis=0)

    fig, ax = plt.subplots(figsize=(11, 5.2))
    for i in range(min(25, len(m_anchor))):
        ax.plot(
            x_future,
            m_anchor[i],
            color="#4A90E2",
            alpha=0.14,
            linewidth=1.0,
            label="Sample Top Paths" if i == 0 else None,
        )

    ax.fill_between(
        x_future,
        p10,
        p90,
        color="#4A90E2",
        alpha=0.22,
        label="Probability Band (10th - 90th Percentile)",
    )
    ax.plot(x_hist, history, color="#1F2937", linewidth=2.2, label="Historical Data")
    ax.plot(
        x_future,
        f_anchor,
        color="#E11D48",
        linewidth=2.5,
        marker="o",
        markersize=4,
        label="Weighted Forecast (Top Paths)",
    )
    ax.plot(
        x_future,
        p50,
        color="#059669",
        linestyle="--",
        linewidth=1.5,
        label="Median Scenario (P50)",
    )
    ax.axvline(x=len(history) - 1, color="#6B7280", linestyle=":", linewidth=1.3)
    ax.set_title(
        f"Forecast: {query} | Upward: {upward_agreement_pct:.1f}% | Confidence: {estimated_confidence_pct:.1f}%",
        fontsize=11,
        pad=10,
    )
    ax.set_xlabel("Time Steps (History -> Future Horizon)")
    ax.set_ylabel("Value")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="best", fontsize=9)
    fig.tight_layout()
    return fig
