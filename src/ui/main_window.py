"""Main application window."""

from __future__ import annotations

import threading

import customtkinter as ctk

from src.config import load_firebase_config, get_project_id
from src.firebase.firestore_service import FirestoreService


class MainWindow(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        self.title("Weighbridge")
        self.geometry("520x360")
        self.resizable(False, False)

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._check_connection()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, corner_radius=12)
        container.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(
            container,
            text="Weighbridge",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(pady=(20, 4))

        self.status_label = ctk.CTkLabel(
            container,
            text="Checking Firebase connection...",
            font=ctk.CTkFont(size=16),
            text_color="gray",
        )
        self.status_label.pack(pady=(8, 16))

        self.details_text = ctk.CTkTextbox(container, height=160, width=420)
        self.details_text.pack(pady=(0, 16))
        self.details_text.configure(state="disabled")

        ctk.CTkButton(
            container,
            text="Refresh",
            width=420,
            command=self._check_connection,
        ).pack(pady=(0, 12))

    def _set_details(self, content: str) -> None:
        self.details_text.configure(state="normal")
        self.details_text.delete("1.0", "end")
        self.details_text.insert("1.0", content)
        self.details_text.configure(state="disabled")

    def _check_connection(self) -> None:
        self.status_label.configure(text="Checking Firebase connection...", text_color="gray")
        self._set_details("")
        threading.Thread(target=self._fetch_connection, daemon=True).start()

    def _fetch_connection(self) -> None:
        try:
            config = load_firebase_config()
            service = FirestoreService()
            info = service.ping()

            lines = [
                f"Config file: config/firebase_config.json",
                f"Project ID: {get_project_id(config)}",
                f"Collections found: {info['collection_count']}",
            ]
            if info["collections"]:
                lines.append("")
                lines.append("Collections:")
                for name in info["collections"]:
                    lines.append(f"  - {name}")

            self.after(
                0,
                lambda: self.status_label.configure(
                    text="Connection established",
                    text_color="#2ecc71",
                ),
            )
            self.after(0, lambda: self._set_details("\n".join(lines)))
        except Exception as exc:
            self.after(
                0,
                lambda: self.status_label.configure(
                    text="Connection failed",
                    text_color="#e74c3c",
                ),
            )
            self.after(0, lambda: self._set_details(str(exc)))
