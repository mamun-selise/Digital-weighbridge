"""Weight data list view with edit, delete, and print options."""

from __future__ import annotations

import os
import tempfile
import threading
import tkinter.messagebox as messagebox
import tkinter.ttk as ttk
from typing import Any, Callable

import customtkinter as ctk

from src.services.firebase_connection import FirebaseConnectionService


class WeightEditDialog(ctk.CTkToplevel):
    def __init__(self, parent: ctk.CTk, reading: dict[str, Any], on_save: Callable[[dict[str, Any]], None]) -> None:
        super().__init__(parent)

        self.reading = reading
        self.on_save = on_save
        self._fields: dict[str, ctk.CTkEntry] = {}

        self.title("Edit Weight Reading")
        self.geometry("420x480")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        container = ctk.CTkFrame(self, corner_radius=12)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            container,
            text="Edit Weight Reading",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(8, 16))

        form = ctk.CTkFrame(container, fg_color="transparent")
        form.pack(fill="both", expand=True)

        self._add_field(form, "Vehicle Number", "VehicleNumber")
        self._add_field(form, "Driver Name", "DriverName")
        self._add_field(form, "Material", "Material")
        self._add_field(form, "Tare Weight (kg)", "TareWeight")
        self._add_field(form, "Gross Weight (kg)", "GrossWeight")
        self._add_field(form, "Remarks", "Remarks")

        self._set_field_value("VehicleNumber", reading.get("VehicleNumber", ""))
        self._set_field_value("DriverName", reading.get("DriverName", ""))
        self._set_field_value("Material", reading.get("Material", ""))
        self._set_field_value("TareWeight", reading.get("TareWeight", ""))
        self._set_field_value("GrossWeight", reading.get("GrossWeight", ""))
        self._set_field_value("Remarks", reading.get("Remarks", ""))

        ctk.CTkButton(container, text="Save Changes", command=self._handle_save).pack(fill="x", pady=(16, 0))

    def _add_field(self, parent: ctk.CTkFrame, label: str, key: str) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=6)
        ctk.CTkLabel(row, text=label, width=140, anchor="w").pack(side="left")
        entry = ctk.CTkEntry(row, width=220)
        entry.pack(side="left", padx=(8, 0))
        self._fields[key] = entry

    def _set_field_value(self, key: str, value: Any) -> None:
        text = "" if value is None else str(value)
        field = self._fields[key]
        field.delete(0, "end")
        if text:
            field.insert(0, text)

    def _get_value(self, key: str) -> str:
        return self._fields[key].get().strip()

    def _parse_weight(self, key: str, required: bool = False) -> float | None:
        value = self._get_value(key)
        if not value:
            if required:
                raise ValueError(f"{key} is required.")
            return None
        try:
            weight = float(value)
        except ValueError:
            raise ValueError(f"{key} must be a valid number.")
        if weight < 0:
            raise ValueError(f"{key} must be a positive number.")
        return weight

    def _handle_save(self) -> None:
        try:
            tare_weight = self._parse_weight("TareWeight") or 0
            gross_weight = self._parse_weight("GrossWeight") or 0
            if tare_weight <= 0 and gross_weight <= 0:
                raise ValueError("Enter at least tare or gross weight.")
            if tare_weight > 0 and gross_weight > 0 and gross_weight < tare_weight:
                raise ValueError("Gross weight must be greater than or equal to tare weight.")
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc))
            return

        data = {
            "MachineId": self.reading.get("MachineId", ""),
            "MachineCode": self.reading.get("MachineCode", ""),
            "MachineName": self.reading.get("MachineName", ""),
            "VehicleNumber": self._get_value("VehicleNumber"),
            "DriverName": self._get_value("DriverName"),
            "Material": self._get_value("Material"),
            "TareWeight": tare_weight,
            "GrossWeight": gross_weight,
            "Remarks": self._get_value("Remarks"),
            "CreatedBy": self.reading.get("CreatedBy", ""),
            "CreatedAt": self.reading.get("CreatedAt", ""),
        }
        self.on_save(data)
        self.destroy()


class WeightDataView(ctk.CTkFrame):
    TABLE_COLUMNS = (
        ("vehicle", "Vehicle", 90),
        ("machine", "Machine", 80),
        ("driver", "Driver", 90),
        ("material", "Material", 80),
        ("tare", "Tare", 65),
        ("gross", "Gross", 65),
        ("total", "Total", 65),
        ("date", "Date", 120),
    )

    def __init__(
        self,
        parent: ctk.CTk,
        firebase_service: FirebaseConnectionService,
        on_back: Callable[[], None] | None = None,
        user_label: str = "",
    ) -> None:
        super().__init__(parent, corner_radius=12)

        self.firebase_service = firebase_service
        self.on_back = on_back
        self.user_label = user_label
        self._readings_by_id: dict[str, dict[str, Any]] = {}

        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(12, 4))

        if self.on_back is not None:
            ctk.CTkButton(header, text="Back", width=80, command=self.on_back).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Weight Data",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(side="left", padx=12 if self.on_back else 0)

        if self.user_label:
            ctk.CTkLabel(header, text=self.user_label, text_color="gray").pack(side="right")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(8, 4))

        ctk.CTkButton(toolbar, text="Refresh", width=90, command=self.refresh_data).pack(side="left")
        ctk.CTkButton(toolbar, text="Edit", width=90, command=self._handle_edit).pack(side="left", padx=(8, 0))
        ctk.CTkButton(
            toolbar,
            text="Delete",
            width=90,
            fg_color="#c0392b",
            hover_color="#a93226",
            command=self._handle_delete,
        ).pack(side="left", padx=(8, 0))
        ctk.CTkButton(toolbar, text="Print", width=90, command=self._handle_print).pack(side="left", padx=(8, 0))

        self.status_label = ctk.CTkLabel(toolbar, text="", text_color="#e74c3c")
        self.status_label.pack(side="right")

        table_container = ctk.CTkFrame(self, corner_radius=10)
        table_container.pack(fill="both", expand=True, pady=(8, 12))

        columns = [column_id for column_id, _, _ in self.TABLE_COLUMNS]
        self.data_table = ttk.Treeview(
            table_container,
            columns=columns,
            show="headings",
            height=18,
        )

        for column_id, heading, width in self.TABLE_COLUMNS:
            self.data_table.heading(column_id, text=heading)
            self.data_table.column(column_id, width=width, anchor="w")

        scrollbar = ttk.Scrollbar(
            table_container,
            orient="vertical",
            command=self.data_table.yview,
        )
        self.data_table.configure(yscrollcommand=scrollbar.set)
        self.data_table.pack(side="left", fill="both", expand=True, padx=12, pady=12)
        scrollbar.pack(side="right", fill="y", pady=12)

    def refresh_data(self) -> None:
        self.status_label.configure(text="Loading weight data...", text_color="gray")
        threading.Thread(target=self._fetch_data, daemon=True).start()

    def _fetch_data(self) -> None:
        try:
            readings = self.firebase_service.get_weight_readings()
            self.after(0, lambda: self._populate_table(readings))
            self.after(0, lambda: self.status_label.configure(text="", text_color="#e74c3c"))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self.status_label.configure(text=message, text_color="#e74c3c"))

    def _populate_table(self, readings: list[dict[str, Any]]) -> None:
        self.data_table.delete(*self.data_table.get_children())
        self._readings_by_id = {
            str(reading.get("id")): reading for reading in readings if reading.get("id")
        }

        for reading in readings:
            created_at = str(reading.get("CreatedAt", ""))
            if "T" in created_at:
                created_at = created_at.replace("T", " ")[:19]

            self.data_table.insert(
                "",
                "end",
                iid=reading.get("id"),
                values=(
                    reading.get("VehicleNumber", ""),
                    reading.get("MachineCode", ""),
                    reading.get("DriverName", ""),
                    reading.get("Material", ""),
                    reading.get("TareWeight", ""),
                    reading.get("GrossWeight", ""),
                    reading.get("TotalWeight", ""),
                    created_at,
                ),
            )

    def _get_selected_reading(self) -> tuple[str, dict[str, Any]] | None:
        selected = self.data_table.selection()
        if not selected:
            return None
        reading_id = selected[0]
        reading = self._readings_by_id.get(reading_id)
        if reading is None:
            return None
        return reading_id, reading

    def _handle_edit(self) -> None:
        selected = self._get_selected_reading()
        if selected is None:
            self.status_label.configure(text="Select a weight record to edit.", text_color="#e74c3c")
            return

        reading_id, reading = selected
        WeightEditDialog(self.winfo_toplevel(), reading, lambda data: self._save_edit(reading_id, data))

    def _save_edit(self, reading_id: str, data: dict[str, Any]) -> None:
        self.status_label.configure(text="Saving changes...", text_color="gray")
        threading.Thread(
            target=self._update_reading,
            args=(reading_id, data),
            daemon=True,
        ).start()

    def _update_reading(self, reading_id: str, data: dict[str, Any]) -> None:
        try:
            self.firebase_service.save_or_update_weight_reading(data, reading_id)
            self.after(0, lambda: self.status_label.configure(text="Record updated.", text_color="#2ecc71"))
            self.after(0, self.refresh_data)
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self.status_label.configure(text=message, text_color="#e74c3c"))

    def _handle_delete(self) -> None:
        selected = self._get_selected_reading()
        if selected is None:
            self.status_label.configure(text="Select a weight record to delete.", text_color="#e74c3c")
            return

        reading_id, reading = selected
        vehicle = reading.get("VehicleNumber", "N/A")
        gross = reading.get("GrossWeight", "")
        if not messagebox.askyesno(
            "Delete Weight Record",
            f"Delete record for vehicle {vehicle} (Gross: {gross})?",
        ):
            return

        self.status_label.configure(text="Deleting record...", text_color="gray")
        threading.Thread(target=self._delete_reading, args=(reading_id,), daemon=True).start()

    def _delete_reading(self, reading_id: str) -> None:
        try:
            self.firebase_service.delete_weight_reading(reading_id)
            self.after(0, lambda: self.status_label.configure(text="Record deleted.", text_color="#2ecc71"))
            self.after(0, self.refresh_data)
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self.status_label.configure(text=message, text_color="#e74c3c"))

    def _handle_print(self) -> None:
        selected = self._get_selected_reading()
        if selected is None:
            self.status_label.configure(text="Select a weight record to print.", text_color="#e74c3c")
            return

        _, reading = selected
        self._print_reading(reading)

    def _format_print_text(self, reading: dict[str, Any]) -> str:
        created_at = str(reading.get("CreatedAt", "")).replace("T", " ")[:19]
        lines = [
            "WEIGHBRIDGE WEIGHT TICKET",
            "=" * 40,
            f"Vehicle Number : {reading.get('VehicleNumber', '')}",
            f"Driver Name    : {reading.get('DriverName', '')}",
            f"Machine        : {reading.get('MachineCode', '')} - {reading.get('MachineName', '')}",
            f"Material       : {reading.get('Material', '')}",
            "-" * 40,
            f"Tare Weight    : {reading.get('TareWeight', '')} kg",
            f"Gross Weight   : {reading.get('GrossWeight', '')} kg",
            f"Total Weight   : {reading.get('TotalWeight', '')} kg",
            "-" * 40,
            f"Remarks        : {reading.get('Remarks', '')}",
            f"Created By     : {reading.get('CreatedBy', '')}",
            f"Date           : {created_at}",
            "=" * 40,
        ]
        return "\n".join(lines)

    def _print_reading(self, reading: dict[str, Any]) -> None:
        content = self._format_print_text(reading)

        preview = ctk.CTkToplevel(self.winfo_toplevel())
        preview.title("Print Preview")
        preview.geometry("460x520")
        preview.transient(self.winfo_toplevel())
        preview.grab_set()

        ctk.CTkLabel(preview, text="Print Preview", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(12, 8))

        text_box = ctk.CTkTextbox(preview, width=420, height=360)
        text_box.pack(padx=16, pady=8)
        text_box.insert("1.0", content)
        text_box.configure(state="disabled")

        actions = ctk.CTkFrame(preview, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=(0, 16))

        def send_to_printer() -> None:
            try:
                with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as handle:
                    handle.write(content)
                    temp_path = handle.name
                os.startfile(temp_path, "print")
                self.status_label.configure(text="Sent to printer.", text_color="#2ecc71")
                preview.destroy()
            except Exception as exc:
                messagebox.showerror("Print Error", str(exc))

        ctk.CTkButton(actions, text="Print", command=send_to_printer).pack(side="left")
        ctk.CTkButton(actions, text="Close", command=preview.destroy).pack(side="right")
