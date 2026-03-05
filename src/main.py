from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.config import load_settings
from src.mood.ml import load_model, save_model, train_and_evaluate
from src.mood.rules import add_rule_based_mood
from src.mood.schema import DATASET_COLUMNS, FEATURE_COLUMNS
from src.spotify.api import (
    fetch_recent_tracks,
    fetch_top_tracks,
    merge_track_features,
    tracks_to_rows,
)
from src.spotify.auth import SpotifyAuth
from src.spotify.client import SpotifyClient
from src.utils.io import ensure_dir, save_csv, save_json
from src.utils.logging import get_logger
from src.utils.plotting import plot_mood_distribution, plot_pca_scatter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Spotify Mood Analyzer")
    parser.add_argument(
        "--source",
        choices=["top", "recent"],
        default="top",
        help="Track source (default: top)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Number of tracks to fetch (default: 20, max: 50)",
    )
    parser.add_argument(
        "--time-range",
        choices=["short_term", "medium_term", "long_term"],
        default="short_term",
        help="Spotify top tracks time range",
    )
    parser.add_argument("--train", action="store_true", help="Train and save ML model")
    parser.add_argument(
        "--predict",
        action="store_true",
        help="Load saved model and predict moods",
    )
    parser.add_argument(
        "--model",
        choices=["logreg", "random_forest"],
        default="logreg",
        help="Model type used when --train is present",
    )
    parser.add_argument(
        "--out-dir",
        default="outputs",
        help="Output directory (default: outputs)",
    )

    args = parser.parse_args()
    args.limit = max(1, min(50, args.limit))
    return args


def build_dataset(client: SpotifyClient, source: str, limit: int, time_range: str) -> pd.DataFrame:
    if source == "recent":
        tracks = fetch_recent_tracks(client, limit)
    else:
        tracks = fetch_top_tracks(client, limit, time_range)

    if not tracks:
        return pd.DataFrame(columns=DATASET_COLUMNS)

    track_rows = tracks_to_rows(tracks)
    track_ids = [row["track_id"] for row in track_rows if row.get("track_id")]

    audio_features = client.get_audio_features(track_ids)
    merged_rows = merge_track_features(track_rows, audio_features)
    labeled_rows = [add_rule_based_mood(row) for row in merged_rows]

    df = pd.DataFrame(labeled_rows)
    if df.empty:
        return pd.DataFrame(columns=DATASET_COLUMNS)

    for col in FEATURE_COLUMNS + ["popularity"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    for col in DATASET_COLUMNS:
        if col not in df.columns:
            df[col] = ""

    return df[DATASET_COLUMNS]


def main() -> None:
    logger = get_logger()
    args = parse_args()

    try:
        settings = load_settings()
    except ValueError as exc:
        logger.error(str(exc))
        return

    out_dir = Path(args.out_dir)
    plots_dir = out_dir / "plots"
    model_path = Path("models") / "mood_model.pkl"

    ensure_dir(out_dir)
    ensure_dir(plots_dir)

    logger.info("Authenticating with Spotify...")
    auth = SpotifyAuth(settings)
    client = SpotifyClient(settings, auth)

    try:
        dataset_df = build_dataset(client, args.source, args.limit, args.time_range)
    except Exception as exc:
        logger.error(f"Failed to fetch Spotify data: {exc}")
        return

    if dataset_df.empty:
        logger.error("No tracks available for analysis. Try a different source or time range.")
        return

    dataset_path = out_dir / "dataset.csv"
    save_csv(dataset_df, dataset_path)
    logger.info(f"Saved dataset to {dataset_path}")

    plot_mood_distribution(dataset_df, plots_dir / "mood_distribution.png")
    plot_pca_scatter(dataset_df, plots_dir / "pca_scatter.png")
    logger.info(f"Saved plots to {plots_dir}")

    if args.train:
        try:
            model, report_json, report_df = train_and_evaluate(dataset_df, model_type=args.model)
        except ValueError as exc:
            logger.error(f"Training failed: {exc}")
            return

        save_model(model, model_path)
        save_json(report_json, out_dir / "report.json")
        save_csv(report_df, out_dir / "report.csv")

        logger.info(f"Model saved to {model_path}")
        logger.info(f"Accuracy: {report_json['accuracy']:.4f}")
        logger.info("Classification report:")
        print(report_df.to_string(index=False))

    if args.predict:
        try:
            model = load_model(model_path)
        except FileNotFoundError as exc:
            logger.error(str(exc))
            return

        preds = model.predict(dataset_df[FEATURE_COLUMNS])
        pred_df = dataset_df.copy()
        pred_df["predicted_mood"] = preds
        save_csv(pred_df, out_dir / "predictions.csv")
        logger.info(f"Predictions saved to {out_dir / 'predictions.csv'}")


if __name__ == "__main__":
    main()
