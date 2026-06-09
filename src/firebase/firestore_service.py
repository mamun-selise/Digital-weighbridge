"""Firestore access via Firebase Admin SDK."""

from __future__ import annotations

from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore

from src.config import FIREBASE_CONFIG_PATH, get_project_id, load_firebase_config
from google.cloud.firestore_v1.base_query import FieldFilter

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

    def find_users_by_email(self, email: str) -> list[dict[str, Any]]:
        print(f"Finding users by email: {email}")
        users = [
            {"id": doc.id, **doc.to_dict()}
            for doc in self._db.collection("Users")
            .where(filter=FieldFilter("Email", "==", email))
            .stream()
        ]
        print(f"Found {len(users)} users")
        return users

    def register_machine(self, data: dict[str, Any]) -> str:
        """Save a weighbridge machine document and return its Firestore ID."""
        _, doc_ref = self._db.collection("Machines").add(data)
        return doc_ref.id

    def list_machines(self) -> list[dict[str, Any]]:
        """Return all registered weighbridge machines."""
        machines = [
            {"id": doc.id, **doc.to_dict()}
            for doc in self._db.collection("Machines").stream()
        ]
        machines.sort(key=lambda machine: str(machine.get("MachineCode", "")).lower())
        return machines

    def save_weight_reading(self, data: dict[str, Any]) -> str:
        """Save a weighbridge weight reading and return its Firestore ID."""
        _, doc_ref = self._db.collection("WeightReadings").add(data)
        return doc_ref.id

    def list_weight_readings(self) -> list[dict[str, Any]]:
        """Return all saved weighbridge weight readings."""
        readings = [
            {"id": doc.id, **doc.to_dict()}
            for doc in self._db.collection("WeightReadings").stream()
        ]
        readings.sort(key=lambda reading: str(reading.get("CreatedAt", "")), reverse=True)
        return readings

    def delete_weight_reading(self, reading_id: str) -> None:
        """Delete a weighbridge weight reading by document ID."""
        self._db.collection("WeightReadings").document(reading_id).delete()

    def update_weight_reading(self, reading_id: str, data: dict[str, Any]) -> None:
        """Update a weighbridge weight reading by document ID."""
        self._db.collection("WeightReadings").document(reading_id).update(data)
