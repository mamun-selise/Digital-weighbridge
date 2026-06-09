"""Machine registration master entry view."""

from __future__ import annotations

import threading
import tkinter.ttk as ttk
from typing import Any, Callable

import customtkinter as ctk

from src.services.firebase_connection import FirebaseConnectionService


class MachineRegistrationView(ctk.CTkFrame):
    TABLE_COLUMNS = (
        ("code", "Code", 90),
        ("name", "Name", 130),
        ("location", "Location", 110),
        ("capacity", "Capacity", 80),
        ("status", "Status", 80),
    )

    def __init__(
        self,
        parent: ctk.CTk,
        firebase_service: FirebaseConnectionService,
        created_by: str,
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(parent, corner_radius=12)

        self.firebase_service = firebase_service
        self.created_by = created_by
        self.on_back = on_back
        self._fields: dict[str, ctk.CTkEntry | ctk.CTkComboBox] = {}

        self._build_ui()
        self.refresh_machines()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(12, 4))

        ctk.CTkButton(
            header,
            text="Back",
            width=80,
            command=self.on_back,
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Machine Registration",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(side="left", padx=12)

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, pady=(8, 0))

        self._build_form_panel(content)
        self._build_table_panel(content)

    def _build_form_panel(self, parent: ctk.CTkFrame) -> None:
        left_panel = ctk.CTkFrame(parent, corner_radius=10)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 8))

        form = ctk.CTkScrollableFrame(left_panel, width=380, height=300)
        form.pack(fill="both", expand=True, padx=12, pady=(12, 8))

        self._add_field(form, "Machine Name", "MachineName", required=True)
        self._add_field(form, "Machine Code", "MachineCode", required=True)
        self._add_field(form, "Serial Number", "SerialNumber")
        self._add_field(form, "Location", "Location", required=True)
        self._add_field(form, "Capacity (kg)", "Capacity")
        self._add_field(form, "Manufacturer", "Manufacturer")
        self._add_field(form, "Model", "Model")
        self._add_field(form, "Connection Port", "ConnectionPort")
        self._add_combo_field(
            form,
            "Baud Rate",
            "BaudRate",
            values=["1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200"],
            default="9600",
        )
        self._add_combo_field(
            form,
            "Stop Bits",
            "StopBits",
            values=["1", "1.5", "2"],
            default="1",
        )
        self._add_combo_field(
            form,
            "Parity",
            "Parity",
            values=["None", "Even", "Odd", "Mark", "Space"],
            default="None",
        )

        status_row = ctk.CTkFrame(form, fg_color="transparent")
        status_row.pack(fill="x", pady=(4, 8))
        ctk.CTkLabel(status_row, text="Status", width=140, anchor="w").pack(side="left")
        status_field = ctk.CTkComboBox(
            status_row,
            values=["Active", "Inactive"],
            width=220,
        )
        status_field.set("Active")
        status_field.pack(side="left", padx=(8, 0))
        self._fields["Status"] = status_field

        self.status_label = ctk.CTkLabel(left_panel, text="", text_color="#e74c3c")
        self.status_label.pack(pady=(4, 8))

        self.save_button = ctk.CTkButton(
            left_panel,
            text="Save Machine",
            width=380,
            command=self._handle_save,
        )
        self.save_button.pack(pady=(0, 12))

    def _build_table_panel(self, parent: ctk.CTkFrame) -> None:
        right_panel = ctk.CTkFrame(parent, corner_radius=10)
        right_panel.pack(side="right", fill="both", expand=True, padx=(8, 0))

        table_header = ctk.CTkFrame(right_panel, fg_color="transparent")
        table_header.pack(fill="x", padx=12, pady=(12, 8))

        ctk.CTkLabel(
            table_header,
            text="Registered Machines",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            table_header,
            text="Refresh",
            width=80,
            command=self.refresh_machines,
        ).pack(side="right")

        table_container = ctk.CTkFrame(right_panel, fg_color="transparent")
        table_container.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        columns = [column_id for column_id, _, _ in self.TABLE_COLUMNS]
        self.machine_table = ttk.Treeview(
            table_container,
            columns=columns,
            show="headings",
            height=14,
        )

        for column_id, heading, width in self.TABLE_COLUMNS:
            self.machine_table.heading(column_id, text=heading)
            self.machine_table.column(column_id, width=width, anchor="w")

        scrollbar = ttk.Scrollbar(
            table_container,
            orient="vertical",
            command=self.machine_table.yview,
        )
        self.machine_table.configure(yscrollcommand=scrollbar.set)

        self.machine_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _add_field(
        self,
        parent: ctk.CTkScrollableFrame,
        label: str,
        key: str,
        required: bool = False,
    ) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=6)

        label_text = f"{label} *" if required else label
        ctk.CTkLabel(row, text=label_text, width=140, anchor="w").pack(side="left")

        entry = ctk.CTkEntry(row, width=220)
        entry.pack(side="left", padx=(8, 0))
        self._fields[key] = entry

    def _add_combo_field(
        self,
        parent: ctk.CTkScrollableFrame,
        label: str,
        key: str,
        values: list[str],
        default: str,
    ) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=6)

        ctk.CTkLabel(row, text=label, width=140, anchor="w").pack(side="left")

        combo = ctk.CTkComboBox(row, width=220, values=values)
        combo.set(default)
        combo.pack(side="left", padx=(8, 0))
        self._fields[key] = combo

    def refresh_machines(self) -> None:
        threading.Thread(target=self._fetch_machines, daemon=True).start()

    def _fetch_machines(self) -> None:
        try:
            machines = self.firebase_service.get_machines()
            self.after(0, lambda: self._populate_table(machines))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self.status_label.configure(text=message, text_color="#e74c3c"))

    def _populate_table(self, machines: list[dict[str, Any]]) -> None:
        self.machine_table.delete(*self.machine_table.get_children())

        for machine in machines:
            capacity = machine.get("Capacity")
            capacity_text = "" if capacity is None else str(capacity)
            self.machine_table.insert(
                "",
                "end",
                iid=machine.get("id"),
                values=(
                    machine.get("MachineCode", ""),
                    machine.get("MachineName", ""),
                    machine.get("Location", ""),
                    capacity_text,
                    machine.get("Status", ""),
                ),
            )

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.save_button.configure(state=state)
        for field in self._fields.values():
            field.configure(state=state)

    def _handle_save(self) -> None:
        self.status_label.configure(text="", text_color="#e74c3c")

        try:
            data = self._collect_form_data()
        except ValueError as exc:
            self.status_label.configure(text=str(exc), text_color="#e74c3c")
            return

        if not data["MachineName"] or not data["MachineCode"] or not data["Location"]:
            self.status_label.configure(
                text="Machine Name, Machine Code, and Location are required.",
                text_color="#e74c3c",
            )
            return

        if data["Capacity"] is not None and data["Capacity"] < 0:
            self.status_label.configure(text="Capacity must be a positive number.", text_color="#e74c3c")
            return

        self._set_busy(True)
        self.status_label.configure(text="Saving machine...", text_color="gray")
        threading.Thread(target=self._save_machine, args=(data,), daemon=True).start()

    def _collect_form_data(self) -> dict[str, Any]:
        capacity_text = self._get_value("Capacity")
        capacity: float | None = None
        if capacity_text:
            try:
                capacity = float(capacity_text)
            except ValueError:
                raise ValueError("Capacity must be a valid number.")

        return {
            "MachineName": self._get_value("MachineName"),
            "MachineCode": self._get_value("MachineCode"),
            "SerialNumber": self._get_value("SerialNumber"),
            "Location": self._get_value("Location"),
            "Capacity": capacity,
            "Manufacturer": self._get_value("Manufacturer"),
            "Model": self._get_value("Model"),
            "ConnectionPort": self._get_value("ConnectionPort"),
            "BaudRate": self._parse_baud_rate(),
            "StopBits": self._get_value("StopBits") or "1",
            "Parity": self._get_value("Parity") or "None",
            "Status": self._get_value("Status") or "Active",
            "CreatedBy": self.created_by,
        }

    def _parse_baud_rate(self) -> int:
        baud_text = self._get_value("BaudRate") or "9600"
        try:
            return int(baud_text)
        except ValueError:
            raise ValueError("Baud rate must be a valid number.")

    def _get_value(self, key: str) -> str:
        field = self._fields[key]
        if isinstance(field, ctk.CTkComboBox):
            return field.get().strip()
        return field.get().strip()

    def _save_machine(self, data: dict[str, Any]) -> None:
        try:
            result = self.firebase_service.register_machine(data)
            message = f"Machine saved successfully (ID: {result['id']})."
            self.after(0, lambda: self._on_save_success(message))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self._on_save_error(message))

    def _on_save_success(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.configure(text=message, text_color="#2ecc71")
        self._clear_form()
        self.refresh_machines()

    def _on_save_error(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.configure(text=message, text_color="#e74c3c")

    def _clear_form(self) -> None:
        combo_defaults = {
            "Status": "Active",
            "BaudRate": "9600",
            "StopBits": "1",
            "Parity": "None",
        }
        for key, field in self._fields.items():
            if isinstance(field, ctk.CTkComboBox):
                field.set(combo_defaults.get(key, ""))
            else:
                field.delete(0, "end")
