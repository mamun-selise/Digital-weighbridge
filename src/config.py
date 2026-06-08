"""Firebase configuration loader."""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
FIREBASE_CONFIG_PATH = CONFIG_DIR / "firebase_config.json"


def load_firebase_config() -> dict:
    """Load Firebase settings from config/firebase_config.json."""
    if not FIREBASE_CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Missing {FIREBASE_CONFIG_PATH.name}. "
            "Copy firebase_config.example.json and add your Firebase Console values."
        )

    with FIREBASE_CONFIG_PATH.open(encoding="utf-8") as handle:
        config = json.load(handle)

    if config.get("type") == "service_account":
        if not config.get("project_id"):
            raise ValueError("Service account config is missing project_id.")
        return config

    required = ("apiKey", "authDomain", "projectId")
    missing = [key for key in required if not config.get(key) or str(config[key]).startswith("YOUR_")]
    if missing:
        raise ValueError(
            f"Firebase config is incomplete. Update these fields: {', '.join(missing)}"
        )

    return config


def get_project_id(config: dict) -> str:
    return config.get("project_id") or config["projectId"]
