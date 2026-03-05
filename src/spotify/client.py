from __future__ import annotations

from typing import Any

import requests

from src.config import Settings
from src.spotify.auth import SpotifyAuth


class SpotifyClient:
    def __init__(self, settings: Settings, auth: SpotifyAuth) -> None:
        self.settings = settings
        self.auth = auth
        self.base_url = "https://api.spotify.com/v1"
        self.session = requests.Session()

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        token = self.auth.get_valid_access_token()
        response = self.session.get(
            f"{self.base_url}{path}",
            headers={"Authorization": f"Bearer {token}"},
            params=params,
            timeout=self.settings.request_timeout,
        )

        if response.status_code == 401:
            token = self.auth.force_refresh()
            response = self.session.get(
                f"{self.base_url}{path}",
                headers={"Authorization": f"Bearer {token}"},
                params=params,
                timeout=self.settings.request_timeout,
            )

        if response.status_code >= 400:
            detail = response.text[:500]
            raise RuntimeError(
                f"Spotify API call failed ({response.status_code}) for {path}: {detail}"
            )

        return response.json()

    def get_audio_features(self, track_ids: list[str]) -> list[dict[str, Any]]:
        features: list[dict[str, Any]] = []
        for i in range(0, len(track_ids), 100):
            chunk = track_ids[i : i + 100]
            if not chunk:
                continue
            payload = self.get("/audio-features", params={"ids": ",".join(chunk)})
            chunk_features = payload.get("audio_features", []) or []
            for item in chunk_features:
                if item:
                    features.append(item)
        return features
