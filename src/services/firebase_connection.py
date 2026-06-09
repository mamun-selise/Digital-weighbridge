"""Firebase connection and user authentication service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from src.config import get_project_id, load_firebase_config
from src.firebase.firestore_service import FirestoreService


@dataclass
class LoginResult:
    user: dict[str, Any]
    connection: dict[str, Any]


class FirebaseConnectionService:
    def __init__(self) -> None:
        self._config = load_firebase_config()
        self._firestore = FirestoreService()

    def connect(self) -> dict[str, Any]:
        """Establish Firebase connection and return connection details."""
        info = self._firestore.ping()
        info["config"] = self._config
        return info

    def login(self, email: str, password: str) -> LoginResult:
        """Connect to Firebase and verify user credentials from the users collection."""
        print(f"Email: {email}")
        print(f"Password: {password}")

        connection = self.connect()
        user = self._authenticate_user(email, password)
        connection["email"] = email

        return LoginResult(user=user, connection=connection)

    def _authenticate_user(self, email: str, password: str) -> dict[str, Any]:
        users = self._firestore.find_users_by_email(email)[0]
        if not users:
            raise ValueError("Invalid email or password.")
        if str(users.get("Password", "")) != password:
            raise ValueError("Invalid email or password.")

        return users

    def register_machine(self, machine_data: dict[str, Any]) -> dict[str, Any]:
        """Register a weighbridge machine in Firestore."""
        required_fields = ("MachineName", "MachineCode", "Location")
        missing = [field for field in required_fields if not str(machine_data.get(field, "")).strip()]
        if missing:
            raise ValueError(f"Required fields missing: {', '.join(missing)}")

        payload = {
            **machine_data,
            "CreatedAt": datetime.now(timezone.utc).isoformat(),
            "CreatedBy": str(machine_data.get("CreatedBy", "")),
        }
        machine_id = self._firestore.register_machine(payload)
        return {"id": machine_id, **payload}

    def get_machines(self) -> list[dict[str, Any]]:
        """Fetch all registered weighbridge machines."""
        return self._firestore.list_machines()

    def _normalize_weight_payload(self, reading_data: dict[str, Any]) -> dict[str, Any]:
        tare_weight = float(reading_data.get("TareWeight") or 0)
        gross_weight = float(reading_data.get("GrossWeight") or 0)

        if tare_weight <= 0 and gross_weight <= 0:
            raise ValueError("Enter at least tare or gross weight.")

        if tare_weight > 0 and gross_weight > 0 and gross_weight < tare_weight:
            raise ValueError("Gross weight must be greater than or equal to tare weight.")

        total_weight = gross_weight - tare_weight if tare_weight > 0 and gross_weight > 0 else 0
        return {
            **reading_data,
            "TareWeight": tare_weight,
            "GrossWeight": gross_weight,
            "TotalWeight": total_weight,
        }

    def save_weight_reading(self, reading_data: dict[str, Any]) -> dict[str, Any]:
        """Save a weighbridge weight reading to Firestore."""
        payload = {
            **self._normalize_weight_payload(reading_data),
            "CreatedAt": datetime.now(timezone.utc).isoformat(),
            "CreatedBy": str(reading_data.get("CreatedBy", "")),
        }
        reading_id = self._firestore.save_weight_reading(payload)
        return {"id": reading_id, **payload}

    def get_weight_readings(self) -> list[dict[str, Any]]:
        """Fetch all saved weighbridge weight readings."""
        return self._firestore.list_weight_readings()

    def delete_weight_reading(self, reading_id: str) -> None:
        """Delete a weighbridge weight reading from Firestore."""
        if not str(reading_id).strip():
            raise ValueError("Reading ID is required.")
        self._firestore.delete_weight_reading(reading_id)

    def update_weight_reading(self, reading_id: str, reading_data: dict[str, Any]) -> dict[str, Any]:
        """Update a weighbridge weight reading in Firestore."""
        if not str(reading_id).strip():
            raise ValueError("Reading ID is required.")

        payload = {
            **self._normalize_weight_payload(reading_data),
            "UpdatedAt": datetime.now(timezone.utc).isoformat(),
        }
        self._firestore.update_weight_reading(reading_id, payload)
        return {"id": reading_id, **payload}

    def save_or_update_weight_reading(
        self,
        reading_data: dict[str, Any],
        reading_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a new reading or update an existing one when ID is provided."""
        if reading_id and str(reading_id).strip():
            return self.update_weight_reading(reading_id, reading_data)
        return self.save_weight_reading(reading_data)

    def get_connection_summary(self, connection: dict[str, Any]) -> str:
        config = connection.get("config") or self._config
        lines = [
            "Config file: config/firebase_config.json",
            f"Project ID: {get_project_id(config)}",
            f"Collections found: {connection.get('collection_count', 0)}",
        ]

        collections = connection.get("collections") or []
        if collections:
            lines.append("")
            lines.append("Collections:")
            for name in collections:
                lines.append(f"  - {name}")

        return "\n".join(lines)
