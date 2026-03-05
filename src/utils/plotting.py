from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.decomposition import PCA

from src.mood.schema import FEATURE_COLUMNS


def plot_mood_distribution(df: pd.DataFrame, out_path: Path) -> None:
    mood_counts = df["mood"].value_counts().sort_values(ascending=False)

    plt.figure(figsize=(8, 5))
    mood_counts.plot(kind="bar", color="#2E86AB")
    plt.title("Mood Distribution")
    plt.xlabel("Mood")
    plt.ylabel("Count")
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close()


def plot_pca_scatter(df: pd.DataFrame, out_path: Path) -> None:
    if len(df) < 2:
        return

    features = df[FEATURE_COLUMNS].fillna(0.0)
    transformed = PCA(n_components=2, random_state=42).fit_transform(features)

    plot_df = pd.DataFrame(transformed, columns=["pc1", "pc2"])
    plot_df["mood"] = df["mood"].values

    plt.figure(figsize=(8, 6))
    for mood, group in plot_df.groupby("mood"):
        plt.scatter(group["pc1"], group["pc2"], label=mood, alpha=0.7)

    plt.title("PCA Projection of Track Audio Features")
    plt.xlabel("Principal Component 1")
    plt.ylabel("Principal Component 2")
    plt.legend(title="Mood")
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close()
