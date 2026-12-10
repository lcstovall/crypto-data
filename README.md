# Elon Musk's Tweets and Dogecoin

Code and data for the paper's Dogecoin trading-activity, return, and
next-day-price analyses. The five PDFs used by the paper are in
[`figs/`](figs/). The paper is maintained separately.

## Repository

- [`scripts/`](scripts/): generators for the paper's three event figures.
- [`analysis/predictions_figures.ipynb`](analysis/predictions_figures.ipynb):
  chronological train/test models, metrics, and prediction figures.
- [`data/raw/`](data/raw/): archived tweet and DOGE hourly source data.
- [`data/processed/`](data/processed/): frozen inputs for the analyses.
- [`figs/`](figs/): paper figure PDFs.
- [`results/`](results/): model metrics, event estimates, and event audits.

See the [data guide](data/README.md) for source links, selection rules,
reproduction details, and limitations.

## Reproduce the analysis

The commands below were tested with Python 3.13.3. They use the saved inputs;
they do not download data. Regenerating outputs overwrites the corresponding
figure and estimate files.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/plot_doge_trading_activity.py
python scripts/plot_prepost_tweet_return_difference.py
(cd analysis && python -m nbconvert --to notebook --execute --inplace predictions_figures.ipynb)
```

The notebook compares the models with a previous-day-close persistence
baseline on the full chronological test set. It prints an MSE table and
DOGE MSE, RMSE, MAE, and R² for each model, and saves the metrics in
`results/doge_prediction_metrics.csv`. The prediction figures show only a
100-observation segment of that test set.

## License

The project's original code is available under the [MIT License](LICENSE).
Third-party data are subject to their own source terms; see the
[data guide](data/README.md).
