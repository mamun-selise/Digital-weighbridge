"""Login window with email, password, and Firebase authentication."""

from __future__ import annotations

import threading
from typing import Callable

import customtkinter as ctk

from src.services.firebase_connection import FirebaseConnectionService, LoginResult


class LoginWindow(ctk.CTk):
    def __init__(self, on_login_success: Callable[[LoginResult], None] | None = None) -> None:
        super().__init__()
        self.on_login_success = on_login_success
        self.firebase_service = FirebaseConnectionService()

        self.title("Weighbridge - Login")
        self.geometry("420x420")
        self.resizable(False, False)

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, corner_radius=12)
        container.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(
            container,
            text="Weighbridge",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(pady=(20, 4))

        ctk.CTkLabel(
            container,
            text="Sign in with your account",
            text_color="gray",
        ).pack(pady=(0, 24))

        self.email_entry = ctk.CTkEntry(
            container,
            placeholder_text="Email",
            width=320,
            height=40,
        )
        self.email_entry.pack(pady=8)

        self.password_entry = ctk.CTkEntry(
            container,
            placeholder_text="Password",
            show="*",
            width=320,
            height=40,
        )
        self.password_entry.pack(pady=8)
        self.password_entry.bind("<Return>", lambda _event: self._handle_login())

        self.status_label = ctk.CTkLabel(
            container,
            text="",
            text_color="#e74c3c",
            wraplength=320,
        )
        self.status_label.pack(pady=(12, 8))

        self.login_button = ctk.CTkButton(
            container,
            text="Login",
            width=320,
            height=42,
            command=self._handle_login,
        )
        self.login_button.pack(pady=6)

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.login_button.configure(state=state)
        self.email_entry.configure(state=state)
        self.password_entry.configure(state=state)

    def _handle_login(self) -> None:
        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        if not email or not password:
            self.status_label.configure(text="Email and password are required.", text_color="#e74c3c")
            return

        self._set_busy(True)
        self.status_label.configure(text="Connecting to Firebase...", text_color="gray")

        threading.Thread(
            target=self._login,
            args=(email, password),
            daemon=True,
        ).start()

    def _login(self, email: str, password: str) -> None:
        try:
            result = self.firebase_service.login(email, password)
            self.after(0, lambda: self._on_success(result))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self._on_error(message))

    def _on_success(self, result: LoginResult) -> None:
        self._set_busy(False)
        self.status_label.configure(text="Login successful", text_color="#2ecc71")
        self.destroy()

        if self.on_login_success:
            self.on_login_success(result)

    def _on_error(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.configure(text=message, text_color="#e74c3c")
