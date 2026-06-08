"""Firestore access via Firebase Admin SDK."""

from __future__ import annotations

from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore

from src.config import FIREBASE_CONFIG_PATH, get_project_id, load_firebase_config

_app: firebase_admin.App | None = None
_db: firestore.Client | None = None


def initialize_firestore() -> firestore.Client:
    """Initialize Firebase Admin and return a Firestore client."""
    global _app, _db

    if _db is not None:
        return _db

    config = load_firebase_config()

    if not firebase_admin._apps:
        if config.get("type") == "service_account":
            cred = credentials.Certificate(config)
        else:
            cred = credentials.Certificate(str(FIREBASE_CONFIG_PATH))

        _app = firebase_admin.initialize_app(
            cred,
            {"projectId": get_project_id(config)},
        )
    else:
        _app = firebase_admin.get_app()

    _db = firestore.client()
    return _db


class FirestoreService:
    def __init__(self) -> None:
        self._db = initialize_firestore()
        self._config = load_firebase_config()

    def ping(self) -> dict[str, Any]:
        """Verify Firestore connectivity."""
        collections = [col.id for col in self._db.collections()]
        return {
            "connected": True,
            "project_id": get_project_id(self._config),
            "collection_count": len(collections),
            "collections": collections[:10],
        }
