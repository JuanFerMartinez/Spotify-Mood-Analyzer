# Spotify Mood Analyzer

Spotify Mood Analyzer is a Python 3.10+ portfolio project that fetches your Spotify listening data, builds a labeled dataset, trains an explainable baseline mood classifier, and saves reports/plots.

## Features

- OAuth Authorization Code flow with local callback: `http://127.0.0.1:8888/callback`
- Token cache with refresh support in `.cache/tokens.json`
- Data sources:
  - Top Tracks (`--source top`)
  - Recently Played (`--source recent`)
- Audio Features enrichment + CSV dataset creation
- Explainable rule-based mood labels from valence/energy
- Supervised ML:
  - Logistic Regression baseline
  - Random Forest option
- Evaluation outputs:
  - Accuracy
  - Classification report
  - `outputs/report.json`
  - `outputs/report.csv`
- Plots generated with matplotlib:
  - Mood distribution bar chart
  - 2D PCA scatter plot colored by mood

## Project Structure

```text
spotify-mood-analyzer/
  src/
    __init__.py
    main.py
    config.py
    spotify/
      __init__.py
      auth.py
      client.py
      api.py
    mood/
      __init__.py
      rules.py
      ml.py
      schema.py
    utils/
      __init__.py
      io.py
      plotting.py
      logging.py
  models/
    .gitkeep
  outputs/
    .gitkeep
    plots/
      .gitkeep
  tests/
    test_rules.py
  requirements.txt
  README.md
  LICENSE
```

## Spotify Developer Setup

1. Go to the Spotify Developer Dashboard: <https://developer.spotify.com/dashboard>
2. Create an app (or open an existing app).
3. In app settings, add this Redirect URI exactly:
   - `http://127.0.0.1:8888/callback`
4. Copy your `Client ID` and `Client Secret`.

## Environment Variables

Create `.env` from `.env.example` and fill your credentials.

`.env.example`:

```env
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

Security notes:

- `.env` is gitignored.
- Token cache is stored in `.cache/tokens.json` and gitignored.
- Do not commit credentials.

## Installation

```bash
python -m venv .venv
# Activate virtual env
pip install -r requirements.txt
```

## CLI Usage

Main command:

```bash
python -m src.main --source top --limit 50 --time-range short_term --train
```

Available flags:

- `--source top|recent` (default: `top`)
- `--limit` (default: `20`, max: `50`)
- `--time-range short_term|medium_term|long_term` (default: `short_term`)
- `--train` trains/evaluates model and saves model + reports
- `--predict` loads saved model and predicts moods for fetched tracks
- `--out-dir outputs` (default: `outputs`)
- `--model logreg|random_forest` (default: `logreg`, used with `--train`)

Examples:

```bash
python -m src.main --source top --limit 50 --train
python -m src.main --source recent --limit 30 --predict
python -m src.main --source top --limit 50 --train --model random_forest
```

## Generated Outputs

After running, you should see:

- `outputs/dataset.csv`: merged metadata + audio features + rule-based mood labels
- `outputs/report.json`: evaluation metrics including accuracy
- `outputs/report.csv`: tabular classification report
- `outputs/predictions.csv`: model predictions (if `--predict`)
- `outputs/plots/mood_distribution.png`
- `outputs/plots/pca_scatter.png`
- `models/mood_model.pkl` (if `--train`)

## ML Approach

1. Fetch tracks and audio features from Spotify.
2. Apply explainable rules to create labels:
   - High valence + high energy -> `happy`
   - Low valence + high energy -> `angry`
   - High valence + low energy -> `relaxed`
   - Otherwise -> `sad`
3. Train a supervised model using audio features:
   - Baseline: Logistic Regression
   - Optional: Random Forest
4. Evaluate with train/test split and classification report.

## Tests

Run:

```bash
pytest -q
```

## Future Improvements

- Add cross-validation and hyperparameter tuning.
- Add feature importance and SHAP explanations.
- Persist historical datasets over time.
- Add a Streamlit dashboard for interactive exploration.
- Add CI workflow (lint, tests, build checks).

## License

MIT License. See `LICENSE`.

## Quickstart

```bash
python -m venv .venv
(.venv activation)
pip install -r requirements.txt
python -m src.main --source top --limit 50 --train
python -m src.main --source top --limit 50 --predict
```
