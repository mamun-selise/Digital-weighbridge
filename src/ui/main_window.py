"""Main application window after login."""

from __future__ import annotations

import threading
import tkinter as tk

import customtkinter as ctk

from src.services.firebase_connection import FirebaseConnectionService, LoginResult
from src.ui.machine_registration_view import MachineRegistrationView
from src.ui.weight_data_view import WeightDataView
from src.ui.weight_reading_view import WeightReadingView


class MainWindow(ctk.CTk):
    def __init__(self, login_result: LoginResult) -> None:
        super().__init__()

        self.login_result = login_result
        self.user = login_result.user
        self.connection_info = login_result.connection
        self.firebase_service = FirebaseConnectionService()

        self.title("Weighbridge")
        self.geometry("920x560")
        self.resizable(False, False)

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.home_view: ctk.CTkFrame | None = None
        self.machine_registration_view: MachineRegistrationView | None = None
        self.weight_reading_view: WeightReadingView | None = None
        self.weight_data_view: WeightDataView | None = None

        self._build_menu()
        self._build_ui()
        self._show_home()

    def _build_menu(self) -> None:
        menu_bar = tk.Menu(self)
        self.configure(menu=menu_bar)

        master_entry_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="Master Entry", menu=master_entry_menu)
        master_entry_menu.add_command(
            label="Machine Registration",
            command=self._open_machine_registration,
        )

        weighing_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="Weighing Entry", menu=weighing_menu)
        weighing_menu.add_command(
            label="Read Machine Data",
            command=self._open_weight_reading,
        )

        reports_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="Reports", menu=reports_menu)
        reports_menu.add_command(
            label="Weight Data",
            command=self._open_weight_data,
        )

    def _build_ui(self) -> None:
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=24, pady=24)

    def _hide_views(self) -> None:
        if self.home_view is not None:
            self.home_view.pack_forget()
        if self.machine_registration_view is not None:
            self.machine_registration_view.pack_forget()
        if self.weight_reading_view is not None:
            self.weight_reading_view.pack_forget()
        if self.weight_data_view is not None:
            self.weight_data_view.pack_forget()

    def _show_home(self) -> None:
        self._hide_views()
        self.title("Weighbridge")

        if self.home_view is None:
            self.home_view = self._build_home_view(self.content_frame)

        self.home_view.pack(fill="both", expand=True)
        self._show_connection_info()

    def _open_machine_registration(self) -> None:
        self._hide_views()
        self.title("Weighbridge - Machine Registration")

        if self.machine_registration_view is None:
            created_by = self.user.get("Email") or self.user.get("email", "")
            self.machine_registration_view = MachineRegistrationView(
                self.content_frame,
                firebase_service=self.firebase_service,
                created_by=created_by,
                on_back=self._show_home,
            )

        self.machine_registration_view.pack(fill="both", expand=True)
        self.machine_registration_view.refresh_machines()

    def _open_weight_reading(self) -> None:
        self._hide_views()
        self.title("Weighbridge - Read Machine Data")

        if self.weight_reading_view is None:
            created_by = self.user.get("Email") or self.user.get("email", "")
            self.weight_reading_view = WeightReadingView(
                self.content_frame,
                firebase_service=self.firebase_service,
                created_by=created_by,
                on_back=self._show_home,
            )

        self.weight_reading_view.pack(fill="both", expand=True)
        self.weight_reading_view.refresh_data()

    def _open_weight_data(self) -> None:
        self._hide_views()
        self.title("Weighbridge - Weight Data")

        if self.weight_data_view is None:
            self.weight_data_view = WeightDataView(
                self.content_frame,
                firebase_service=self.firebase_service,
                on_back=self._show_home,
            )

        self.weight_data_view.pack(fill="both", expand=True)
        self.weight_data_view.refresh_data()

    def _build_home_view(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        container = ctk.CTkFrame(parent, corner_radius=12)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(12, 8))

        ctk.CTkLabel(
            header,
            text="Weighbridge",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(side="left")

        email = self.user.get("email", "")
        if email:
            ctk.CTkLabel(header, text=email, text_color="gray").pack(side="right")

        self.status_label = ctk.CTkLabel(
            container,
            text="Connection established",
            font=ctk.CTkFont(size=16),
            text_color="#2ecc71",
        )
        self.status_label.pack(pady=(8, 16))

        self.details_text = ctk.CTkTextbox(container, height=200, width=420)
        self.details_text.pack(pady=(0, 16))
        self.details_text.configure(state="disabled")

        ctk.CTkButton(
            container,
            text="Refresh Connection",
            width=420,
            command=self._check_connection,
        ).pack(pady=(0, 12))

        return container

    def _set_details(self, content: str) -> None:
        self.details_text.configure(state="normal")
        self.details_text.delete("1.0", "end")
        self.details_text.insert("1.0", content)
        self.details_text.configure(state="disabled")

    def _show_connection_info(self) -> None:
        summary = self.firebase_service.get_connection_summary(self.connection_info)
        user_name = self.user.get("name") or self.user.get("email", "")
        lines = [f"Welcome, {user_name}", "", summary]
        self._set_details("\n".join(lines))

    def _check_connection(self) -> None:
        self.status_label.configure(text="Checking Firebase connection...", text_color="gray")
        threading.Thread(target=self._fetch_connection, daemon=True).start()

    def _fetch_connection(self) -> None:
        try:
            connection = self.firebase_service.connect()
            summary = self.firebase_service.get_connection_summary(connection)
            user_name = self.user.get("name") or self.user.get("email", "")
            text = "\n".join([f"Welcome, {user_name}", "", summary])

            self.after(
                0,
                lambda: self.status_label.configure(
                    text="Connection established",
                    text_color="#2ecc71",
                ),
            )
            self.after(0, lambda: self._set_details(text))
        except Exception as exc:
            message = str(exc)
            self.after(
                0,
                lambda: self.status_label.configure(
                    text="Connection failed",
                    text_color="#e74c3c",
                ),
            )
            self.after(0, lambda: self._set_details(message))
