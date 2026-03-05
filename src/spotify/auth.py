from __future__ import annotations

import base64
import json
import secrets
import threading
import time
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from src.config import SCOPES, Settings

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"


@dataclass
class CallbackResult:
    code: str | None = None
    state: str | None = None
    error: str | None = None


class SpotifyAuth:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.cache_path = settings.token_cache_path

    def get_valid_access_token(self) -> str:
        token_data = self._load_tokens()
        if token_data:
            expires_at = float(token_data.get("expires_at", 0))
            if expires_at > time.time() + 30:
                return str(token_data["access_token"])
            refreshed = self._refresh_token(str(token_data.get("refresh_token", "")))
            if refreshed:
                return str(refreshed["access_token"])

        new_tokens = self._authorize()
        return str(new_tokens["access_token"])

    def force_refresh(self) -> str:
        token_data = self._load_tokens()
        refresh_token = str(token_data.get("refresh_token", "")) if token_data else ""
        if not refresh_token:
            token_data = self._authorize()
            return str(token_data["access_token"])

        refreshed = self._refresh_token(refresh_token)
        if not refreshed:
            refreshed = self._authorize()
        return str(refreshed["access_token"])

    def _authorize(self) -> dict[str, Any]:
        parsed = urlparse(self.settings.spotify_redirect_uri)
        if parsed.hostname != "127.0.0.1" or parsed.port != 8888 or parsed.path != "/callback":
            raise ValueError(
                "SPOTIFY_REDIRECT_URI must be exactly http://127.0.0.1:8888/callback"
            )

        state = secrets.token_urlsafe(16)
        callback_result = CallbackResult()
        ready = threading.Event()

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                query = parse_qs(urlparse(self.path).query)
                callback_result.code = query.get("code", [None])[0]
                callback_result.state = query.get("state", [None])[0]
                callback_result.error = query.get("error", [None])[0]

                if callback_result.error:
                    message = "Authorization failed. You can close this tab."
                else:
                    message = "Authorization successful. You can close this tab."

                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(message.encode("utf-8"))
                ready.set()

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
                return

        server = HTTPServer(("127.0.0.1", 8888), CallbackHandler)

        def serve_once() -> None:
            server.timeout = 120
            server.handle_request()

        server_thread = threading.Thread(target=serve_once, daemon=True)
        server_thread.start()

        params = {
            "response_type": "code",
            "client_id": self.settings.spotify_client_id,
            "scope": " ".join(SCOPES),
            "redirect_uri": self.settings.spotify_redirect_uri,
            "state": state,
            "show_dialog": "false",
        }
        auth_link = f"{AUTH_URL}?{urlencode(params)}"
        webbrowser.open(auth_link)

        if not ready.wait(timeout=120):
            server.server_close()
            raise TimeoutError("Timed out waiting for Spotify authorization callback.")

        server.server_close()

        if callback_result.error:
            raise RuntimeError(f"Spotify authorization failed: {callback_result.error}")
        if callback_result.state != state:
            raise RuntimeError("State mismatch in OAuth callback.")
        if not callback_result.code:
            raise RuntimeError("No authorization code received from Spotify.")

        payload = {
            "grant_type": "authorization_code",
            "code": callback_result.code,
            "redirect_uri": self.settings.spotify_redirect_uri,
        }

        response = requests.post(
            TOKEN_URL,
            data=payload,
            headers=self._basic_auth_header(),
            timeout=self.settings.request_timeout,
        )
        self._raise_for_status(response, "token exchange")

        token_data = response.json()
        normalized = self._normalize_token_data(token_data)
        self._save_tokens(normalized)
        return normalized

    def _refresh_token(self, refresh_token: str) -> dict[str, Any] | None:
        if not refresh_token:
            return None

        payload = {"grant_type": "refresh_token", "refresh_token": refresh_token}
        response = requests.post(
            TOKEN_URL,
            data=payload,
            headers=self._basic_auth_header(),
            timeout=self.settings.request_timeout,
        )
        if response.status_code >= 400:
            return None

        token_data = response.json()
        if "refresh_token" not in token_data:
            token_data["refresh_token"] = refresh_token

        normalized = self._normalize_token_data(token_data)
        self._save_tokens(normalized)
        return normalized

    def _basic_auth_header(self) -> dict[str, str]:
        raw = f"{self.settings.spotify_client_id}:{self.settings.spotify_client_secret}"
        encoded = base64.b64encode(raw.encode("utf-8")).decode("utf-8")
        return {
            "Authorization": f"Basic {encoded}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

    def _normalize_token_data(self, token_data: dict[str, Any]) -> dict[str, Any]:
        expires_in = int(token_data.get("expires_in", 3600))
        return {
            "access_token": token_data["access_token"],
            "token_type": token_data.get("token_type", "Bearer"),
            "scope": token_data.get("scope", " ".join(SCOPES)),
            "expires_in": expires_in,
            "expires_at": time.time() + expires_in,
            "refresh_token": token_data.get("refresh_token", ""),
        }

    def _load_tokens(self) -> dict[str, Any] | None:
        if not self.cache_path.exists():
            return None
        with self.cache_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _save_tokens(self, token_data: dict[str, Any]) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        with self.cache_path.open("w", encoding="utf-8") as f:
            json.dump(token_data, f, indent=2)

    @staticmethod
    def _raise_for_status(response: requests.Response, action: str) -> None:
        if response.status_code >= 400:
            detail = response.text[:500]
            raise RuntimeError(
                f"Spotify {action} failed ({response.status_code}): {detail}"
            )
