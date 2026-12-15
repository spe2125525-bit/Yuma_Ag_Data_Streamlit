# Yuma agriculture and canal water (Streamlit)

Interactive dashboard: USDA NASS crop data vs. USGS Yuma Main Canal flow.

## Run locally
    pip install -r requirements.txt
    streamlit run app.py

## Deploy (Streamlit Community Cloud)
1. Create a GitHub repo and upload everything in this folder (keep `data/` and `.streamlit/`).
2. Go to share.streamlit.io, sign in with GitHub, click Create app.
3. Pick the repo, branch `main`, main file path `app.py`, then Deploy.
4. Copy the URL (https://....streamlit.app) into your Canvas submission.

## Files
- app.py: the dashboard (3 pages)
- data/yuma_annual_combined.csv: one row per year, 2015-2025
- data/yuma_sales_by_category.csv: 2017 and 2022 sales by crop category
- .streamlit/config.toml: colors
