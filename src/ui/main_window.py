"""Main application window after login."""

from __future__ import annotations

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

        self.home_view: WeightDataView | None = None
        self.machine_registration_view: MachineRegistrationView | None = None
        self.weight_reading_view: WeightReadingView | None = None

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

    def _show_home(self) -> None:
        self._hide_views()
        self.title("Weighbridge")

        if self.home_view is None:
            user_label = self.user.get("Email") or self.user.get("email", "")
            self.home_view = WeightDataView(
                self.content_frame,
                firebase_service=self.firebase_service,
                user_label=user_label,
            )

        self.home_view.pack(fill="both", expand=True)
        self.home_view.refresh_data()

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
