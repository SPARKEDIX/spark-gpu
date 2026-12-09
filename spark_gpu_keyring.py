"""spark_gpu_keyring.py — per-profile file keyring backend.

Lets google-colab-cli store one OAuth token per Google account profile.
Enable per subprocess:

    PYTHON_KEYRING_BACKEND=spark_gpu_keyring.FileKeyring
    COLAB_PROFILE_DIR=/path/to/profile
"""
from __future__ import annotations

import json
import os

from keyring.backends.fail import Keyring as _FailKeyring


class FileKeyring(_FailKeyring):
    """Stores one credential JSON blob at <profile>/token.json."""

    priority = 200

    def _token_path(self) -> str:
        profile = os.environ.get("COLAB_PROFILE_DIR", "")
        if not profile:
            profile = os.path.join(
                os.path.expanduser("~/.config/colab-cli/accounts/_legacy")
            )
        return os.path.join(profile, "token.json")

    def get_password(self, service: str, username: str) -> str | None:
        try:
            with open(self._token_path(), "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if data.get("service") == service and data.get("username") == username:
                return data.get("value")
            return None
        except Exception:
            return None

    def set_password(self, service: str, username: str, password: str) -> None:
        path = self._token_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        payload = {"service": service, "username": username, "value": password}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=True)
        try:
            os.chmod(path, 0o600)
        except Exception:
            pass

    def delete_password(self, service: str, username: str) -> None:
        try:
            os.remove(self._token_path())
        except FileNotFoundError:
            pass
        except PermissionError:
            raise
