# A Share Quarter Backtest - Streamlit Deploy Guide

This folder is the clean deployment package for Streamlit Community Cloud.

## Files

```text
app.py
requirements.txt
data/
  stock_universe.csv
  quarter_price_data.csv
  quarter_factor_data.csv
  quarter_portfolio.csv
  quarter_backtest.csv
  data_sources.csv
  excluded_extreme_returns.csv
```

## Deploy Steps

1. Create a GitHub repository, for example `a-share-quarter-backtest`.
2. Upload all files in this folder to the repository root.
3. Open https://share.streamlit.io and sign in with GitHub.
4. Click `Create app`.
5. Select:
   - Repository: your GitHub repository
   - Branch: `main`
   - Main file path: `app.py`
6. Click `Deploy`.

## Expected App Metrics

After deployment, the homepage should show:

- Backtest quarters: 11
- Rolling win rate: 63.64%
- Portfolio net value: 2.633
- Maximum drawdown: -7.83%

## Notes

- The app reads local CSV files from the `data/` folder.
- No API key or Streamlit secrets are required.
- Do not upload old backup CSV files as the primary display dataset.
