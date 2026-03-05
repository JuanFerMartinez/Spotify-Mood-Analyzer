from __future__ import annotations

from typing import Any

from src.spotify.client import SpotifyClient


def fetch_top_tracks(
    client: SpotifyClient, limit: int, time_range: str
) -> list[dict[str, Any]]:
    payload = client.get(
        "/me/top/tracks", params={"limit": limit, "time_range": time_range}
    )
    return payload.get("items", []) or []


def fetch_recent_tracks(client: SpotifyClient, limit: int) -> list[dict[str, Any]]:
    payload = client.get("/me/player/recently-played", params={"limit": limit})
    items = payload.get("items", []) or []
    return [item.get("track", {}) for item in items if item.get("track")]


def tracks_to_rows(tracks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for track in tracks:
        artists = ", ".join(a.get("name", "") for a in track.get("artists", []))
        rows.append(
            {
                "track_id": track.get("id", ""),
                "track_name": track.get("name", ""),
                "artist_name": artists,
                "popularity": track.get("popularity", 0),
            }
        )
    return rows


def merge_track_features(
    track_rows: list[dict[str, Any]], feature_rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    feature_map = {f.get("id"): f for f in feature_rows if f.get("id")}
    merged: list[dict[str, Any]] = []

    for row in track_rows:
        track_id = row.get("track_id")
        if not track_id or track_id not in feature_map:
            continue
        feat = feature_map[track_id]
        merged.append(
            {
                **row,
                "tempo": feat.get("tempo"),
                "valence": feat.get("valence"),
                "energy": feat.get("energy"),
                "danceability": feat.get("danceability"),
                "acousticness": feat.get("acousticness"),
                "instrumentalness": feat.get("instrumentalness"),
                "liveness": feat.get("liveness"),
                "speechiness": feat.get("speechiness"),
            }
        )

    return merged
