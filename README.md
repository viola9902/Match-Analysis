# AI Forecast & Match Prediction Project (1,000 Paths)

## Project Structure
- `app.py` — Main Streamlit entry point
- `data/web_fetcher.py` — Historical data & football team stats fetcher
- `models/general_simulator.py` — 1,000-path general time-series simulation engine
- `models/match_simulator.py` — 1,000-path football match simulation engine (Season + Last 5 + H2H)
- `ui/charts_and_reports.py` — Forecast charts, probability bands, and formatted reports
- `pages/1_General_Forecast.py` — General forecasting page
- `pages/2_Match_Predictor.py` — English football match prediction page (1X2, Over/Under 1.5-4.5, BTTS)

## How to Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
