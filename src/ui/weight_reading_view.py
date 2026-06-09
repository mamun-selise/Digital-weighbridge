"""Weighbridge weight reading view."""

from __future__ import annotations

import threading
import tkinter.messagebox as messagebox
import tkinter.ttk as ttk
from typing import Any, Callable

import customtkinter as ctk

from src.services.firebase_connection import FirebaseConnectionService
from src.services.scale_reader import (
    get_serial_settings,
    list_available_ports,
    read_weight_from_scale,
)


class WeightReadingView(ctk.CTkFrame):
    MANUAL_MACHINE_OPTION = "Manual (No Machine)"

    TABLE_COLUMNS = (
        ("machine", "Machine", 90),
        ("vehicle", "Vehicle", 90),
        ("tare", "Tare", 70),
        ("gross", "Gross", 70),
        ("total", "Total", 70),
        ("material", "Material", 90),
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
        self._machines: list[dict[str, Any]] = []
        self._readings_by_id: dict[str, dict[str, Any]] = {}
        self._fields: dict[str, ctk.CTkEntry | ctk.CTkComboBox] = {}
        self._editing_reading_id: str | None = None
        self._editing_reading: dict[str, Any] | None = None

        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(12, 4))

        ctk.CTkButton(header, text="Back", width=80, command=self.on_back).pack(side="left")
        ctk.CTkLabel(
            header,
            text="Read Machine Data",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(side="left", padx=12)

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, pady=(8, 0))

        self._build_form_panel(content)
        self._build_table_panel(content)

    def _build_form_panel(self, parent: ctk.CTkFrame) -> None:
        left_panel = ctk.CTkFrame(parent, corner_radius=10)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 8))

        form = ctk.CTkScrollableFrame(left_panel, width=380, height=360)
        form.pack(fill="both", expand=True, padx=12, pady=(12, 8))

        self._add_machine_field(form)
        self._add_serial_fields(form)
        self._add_field(form, "Vehicle Number", "VehicleNumber")
        self._add_field(form, "Driver Name", "DriverName")
        self._add_field(form, "Material", "Material")
        self._add_combo_field(
            form,
            "First Weighing",
            "FirstWeighing",
            ["Tare", "Gross"],
            "Tare",
        )
        self._add_field(form, "Tare Weight (kg)", "TareWeight")
        self._add_field(form, "Gross Weight (kg)", "GrossWeight")
        self._add_readonly_field(form, "Total Weight (kg)", "TotalWeight")
        self._add_field(form, "Remarks", "Remarks")

        for key in ("TareWeight", "GrossWeight"):
            self._fields[key].bind("<KeyRelease>", self._update_total_weight)

        read_row = ctk.CTkFrame(form, fg_color="transparent")
        read_row.pack(fill="x", pady=(8, 4))
        ctk.CTkButton(
            read_row,
            text="Read Tare",
            width=100,
            command=lambda: self._read_weight("TareWeight"),
        ).pack(side="left")
        ctk.CTkButton(
            read_row,
            text="Read Gross",
            width=100,
            command=lambda: self._read_weight("GrossWeight"),
        ).pack(side="left", padx=(8, 0))
        ctk.CTkLabel(
            read_row,
            text="First weighing can be tare or gross",
            text_color="gray",
        ).pack(side="left", padx=(12, 0))

        self.live_weight_label = ctk.CTkLabel(
            form,
            text="Live Reading: -- kg",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.live_weight_label.pack(anchor="w", pady=(4, 8))

        self.status_label = ctk.CTkLabel(left_panel, text="", text_color="#e74c3c")
        self.status_label.pack(pady=(4, 8))

        self.save_button = ctk.CTkButton(
            left_panel,
            text="Save Weight Reading",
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
            text="Weight Readings",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")

        actions = ctk.CTkFrame(table_header, fg_color="transparent")
        actions.pack(side="right")

        self.delete_button = ctk.CTkButton(
            actions,
            text="Delete",
            width=80,
            fg_color="#c0392b",
            hover_color="#a93226",
            command=self._handle_delete,
        )
        self.delete_button.pack(side="right")

        ctk.CTkButton(
            actions,
            text="Refresh",
            width=80,
            command=self.refresh_data,
        ).pack(side="right", padx=(0, 8))

        ctk.CTkLabel(
            right_panel,
            text="Click a row to complete the missing tare or gross weight",
            text_color="gray",
        ).pack(anchor="w", padx=12, pady=(0, 4))

        table_container = ctk.CTkFrame(right_panel, fg_color="transparent")
        table_container.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        columns = [column_id for column_id, _, _ in self.TABLE_COLUMNS]
        self.reading_table = ttk.Treeview(
            table_container,
            columns=columns,
            show="headings",
            height=14,
        )

        for column_id, heading, width in self.TABLE_COLUMNS:
            self.reading_table.heading(column_id, text=heading)
            self.reading_table.column(column_id, width=width, anchor="w")

        scrollbar = ttk.Scrollbar(
            table_container,
            orient="vertical",
            command=self.reading_table.yview,
        )
        self.reading_table.configure(yscrollcommand=scrollbar.set)

        self.reading_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.reading_table.bind("<<TreeviewSelect>>", self._on_row_select)

    def _add_machine_field(self, parent: ctk.CTkScrollableFrame) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=6)

        ctk.CTkLabel(row, text="Machine", width=140, anchor="w").pack(side="left")
        machine_field = ctk.CTkComboBox(
            row,
            width=220,
            values=["Loading..."],
            command=self._on_machine_selected,
        )
        machine_field.pack(side="left", padx=(8, 0))
        self._fields["Machine"] = machine_field

    def _add_serial_fields(self, parent: ctk.CTkScrollableFrame) -> None:
        ports = list_available_ports() or ["COM1", "COM2", "COM3"]
        self._add_combo_field(parent, "COM Port", "ConnectionPort", ports, ports[0])
        self._add_combo_field(
            parent,
            "Baud Rate",
            "BaudRate",
            ["1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200"],
            "9600",
        )
        self._add_combo_field(parent, "Stop Bits", "StopBits", ["1", "1.5", "2"], "1")
        self._add_combo_field(
            parent,
            "Parity",
            "Parity",
            ["None", "Even", "Odd", "Mark", "Space"],
            "None",
        )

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

    def _add_readonly_field(self, parent: ctk.CTkScrollableFrame, label: str, key: str) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=6)

        ctk.CTkLabel(row, text=label, width=140, anchor="w").pack(side="left")

        entry = ctk.CTkEntry(row, width=220)
        entry.pack(side="left", padx=(8, 0))
        entry.configure(state="disabled")
        self._fields[key] = entry

    def refresh_data(self) -> None:
        threading.Thread(target=self._fetch_data, daemon=True).start()

    def _fetch_data(self) -> None:
        try:
            machines = self.firebase_service.get_machines()
            readings = self.firebase_service.get_weight_readings()
            self.after(0, lambda: self._populate_machines(machines))
            self.after(0, lambda: self._populate_serial_ports())
            self.after(0, lambda: self._populate_table(readings))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self.status_label.configure(text=message, text_color="#e74c3c"))

    def _populate_machines(self, machines: list[dict[str, Any]]) -> None:
        self._machines = machines
        machine_field = self._fields["Machine"]

        labels = [self.MANUAL_MACHINE_OPTION]
        labels.extend(
            f"{machine.get('MachineCode', '')} - {machine.get('MachineName', '')}"
            for machine in machines
        )
        machine_field.configure(values=labels)
        machine_field.set(self.MANUAL_MACHINE_OPTION)
        self._reset_serial_defaults()

    def _populate_serial_ports(self) -> None:
        port_field = self._fields.get("ConnectionPort")
        if not isinstance(port_field, ctk.CTkComboBox):
            return

        current = port_field.get().strip()
        ports = list_available_ports() or ["COM1", "COM2", "COM3"]
        port_field.configure(values=ports)
        if current in ports:
            port_field.set(current)
        elif ports:
            port_field.set(ports[0])

    def _on_machine_selected(self, _choice: str) -> None:
        machine = self._get_selected_machine()
        print(f"Machine: {machine}")
        if machine is None:
            self._reset_serial_defaults()
            return
        self._apply_serial_settings_from_machine(machine)

    def _apply_serial_settings_from_machine(self, machine: dict[str, Any]) -> None:
        settings = get_serial_settings(machine)
        print(f"Settings: {settings}")
        self._set_field_value("ConnectionPort", settings["ConnectionPort"] or self._get_value("ConnectionPort"))
        self._set_field_value("BaudRate", str(settings["BaudRate"]))
        self._set_field_value("StopBits", settings["StopBits"])
        self._set_field_value("Parity", settings["Parity"])

    def _reset_serial_defaults(self) -> None:
        self._populate_serial_ports()
        self._set_field_value("BaudRate", "9600")
        self._set_field_value("StopBits", "1")
        self._set_field_value("Parity", "None")

    def _get_active_serial_settings(self) -> dict[str, Any]:
        port = self._get_value("ConnectionPort")
        baud_text = self._get_value("BaudRate") or "9600"
        try:
            baud_rate = int(baud_text)
        except ValueError:
            raise ValueError("Baud rate must be a valid number.")

        return {
            "ConnectionPort": port,
            "BaudRate": baud_rate,
            "StopBits": self._get_value("StopBits") or "1",
            "Parity": self._get_value("Parity") or "None",
        }

    def _populate_table(self, readings: list[dict[str, Any]]) -> None:
        self.reading_table.delete(*self.reading_table.get_children())
        self._readings_by_id = {
            str(reading.get("id")): reading
            for reading in readings
            if reading.get("id")
        }

        for reading in readings:
            self.reading_table.insert(
                "",
                "end",
                iid=reading.get("id"),
                values=(
                    reading.get("MachineCode", ""),
                    reading.get("VehicleNumber", ""),
                    reading.get("TareWeight", ""),
                    reading.get("GrossWeight", ""),
                    reading.get("TotalWeight", ""),
                    reading.get("Material", ""),
                ),
            )

    def _get_selected_reading_id(self) -> str | None:
        selected = self.reading_table.selection()
        if not selected:
            return None
        return selected[0]

    def _handle_delete(self) -> None:
        reading_id = self._get_selected_reading_id()
        if not reading_id:
            self.status_label.configure(
                text="Select a weight reading to delete.",
                text_color="#e74c3c",
            )
            return

        reading = self._readings_by_id.get(reading_id, {})
        vehicle = reading.get("VehicleNumber", "")
        gross = reading.get("GrossWeight", "")
        confirm = messagebox.askyesno(
            "Delete Weight Reading",
            f"Delete reading for vehicle {vehicle or 'N/A'} (Gross: {gross})?",
        )
        if not confirm:
            return

        self._set_busy(True)
        self.status_label.configure(text="Deleting weight reading...", text_color="gray")
        threading.Thread(target=self._delete_reading, args=(reading_id,), daemon=True).start()

    def _delete_reading(self, reading_id: str) -> None:
        try:
            self.firebase_service.delete_weight_reading(reading_id)
            self.after(0, lambda: self._on_delete_success())
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self._on_delete_error(message))

    def _on_delete_success(self) -> None:
        self._set_busy(False)
        self.status_label.configure(text="Weight reading deleted.", text_color="#2ecc71")
        self.refresh_data()

    def _on_delete_error(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.configure(text=message, text_color="#e74c3c")

    def _on_row_select(self, _event: object | None = None) -> None:
        selected = self.reading_table.selection()
        if not selected:
            return

        reading = self._readings_by_id.get(selected[0])
        if reading is None:
            return

        self._load_reading_record(reading)

    def _load_reading_record(self, reading: dict[str, Any]) -> None:
        self._editing_reading_id = str(reading.get("id", "")) or None
        self._editing_reading = reading
        self.save_button.configure(text="Update Weight Reading")

        self._select_machine(reading.get("MachineCode", ""), reading.get("MachineName", ""))
        self._set_field_value("VehicleNumber", reading.get("VehicleNumber", ""))
        self._set_field_value("DriverName", reading.get("DriverName", ""))
        self._set_field_value("Material", reading.get("Material", ""))
        self._set_field_value("TareWeight", reading.get("TareWeight", ""))
        self._set_field_value("GrossWeight", reading.get("GrossWeight", ""))
        self._set_field_value("Remarks", reading.get("Remarks", ""))
        self.live_weight_label.configure(text="Live Reading: -- kg")
        self._update_total_weight()

        tare_weight = float(reading.get("TareWeight") or 0)
        gross_weight = float(reading.get("GrossWeight") or 0)
        vehicle_number = reading.get("VehicleNumber", "")

        if tare_weight > 0 and gross_weight <= 0:
            self._set_field_value("FirstWeighing", "Tare")
            message = f"Vehicle {vehicle_number} loaded. Tare recorded. Read or enter gross weight."
        elif gross_weight > 0 and tare_weight <= 0:
            self._set_field_value("FirstWeighing", "Gross")
            message = f"Vehicle {vehicle_number} loaded. Gross recorded. Read or enter tare weight."
        else:
            message = f"Vehicle {vehicle_number} loaded. Edit and update if needed."

        self.status_label.configure(text=message, text_color="#2ecc71")

    def _select_machine(self, machine_code: str, machine_name: str) -> None:
        machine_field = self._fields["Machine"]
        if not isinstance(machine_field, ctk.CTkComboBox):
            return

        if not machine_code:
            machine_field.set(self.MANUAL_MACHINE_OPTION)
            return

        for machine in self._machines:
            if machine.get("MachineCode", "") == machine_code:
                label = f"{machine.get('MachineCode', '')} - {machine.get('MachineName', '')}"
                machine_field.set(label)
                self._apply_serial_settings_from_machine(machine)
                return

        machine_field.set(self.MANUAL_MACHINE_OPTION)
        self._reset_serial_defaults()

    def _set_field_value(self, key: str, value: Any) -> None:
        field = self._fields[key]
        text = "" if value is None else str(value)

        if isinstance(field, ctk.CTkComboBox):
            field.set(text)
            return

        field.delete(0, "end")
        if text:
            field.insert(0, text)

    def _get_selected_machine(self) -> dict[str, Any] | None:
        machine_field = self._fields["Machine"]
        if not isinstance(machine_field, ctk.CTkComboBox):
            return None

        selected = machine_field.get().strip()
        if not selected or selected in {"Loading...", self.MANUAL_MACHINE_OPTION}:
            return None

        for machine in self._machines:
            label = f"{machine.get('MachineCode', '')} - {machine.get('MachineName', '')}"
            if label == selected:
                return machine

        return None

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

    def _update_total_weight(self, _event: object | None = None) -> None:
        try:
            tare = self._parse_weight("TareWeight") or 0
            gross = self._parse_weight("GrossWeight")
            total = (gross - tare) if gross is not None else None
        except ValueError:
            total = None

        total_field = self._fields["TotalWeight"]
        total_field.configure(state="normal")
        total_field.delete(0, "end")
        if total is not None:
            total_field.insert(0, f"{total:.2f}")
        total_field.configure(state="disabled")

    def _read_weight(self, target_field: str) -> None:
        target_label = "tare" if target_field == "TareWeight" else "gross"
        machine = self._get_selected_machine()

        try:
            settings = self._get_active_serial_settings()
            port = settings["ConnectionPort"] or "N/A"
        except ValueError as exc:
            self.status_label.configure(text=str(exc), text_color="#e74c3c")
            return

        machine_code = machine.get("MachineCode", "") if machine else "Manual"
        self.status_label.configure(
            text=f"Reading {target_label} weight from {machine_code} ({port})...",
            text_color="gray",
        )

        threading.Thread(
            target=self._fetch_live_weight,
            args=(machine, target_field),
            daemon=True,
        ).start()

    def _fetch_live_weight(self, machine: dict[str, Any] | None, target_field: str) -> None:
        try:
            weight = self._read_scale_weight()
            self.after(0, lambda: self._apply_live_weight(weight, target_field))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self.status_label.configure(text=message, text_color="#e74c3c"))

    def _read_scale_weight(self) -> float:
        settings = self._get_active_serial_settings()
        port = settings["ConnectionPort"]

        if not port:
            raise ValueError(
                "COM port is not configured. Select a COM port and baud rate in the form."
            )

        return read_weight_from_scale(
            port=port,
            baud_rate=settings["BaudRate"],
            stop_bits=settings["StopBits"],
            parity=settings["Parity"],
        )

    def _apply_live_weight(self, weight: float, target_field: str) -> None:
        field = self._fields[target_field]
        field.delete(0, "end")
        field.insert(0, f"{weight:.2f}")
        self.live_weight_label.configure(text=f"Live Reading: {weight:.2f} kg")
        self._update_total_weight()

        label = "Tare" if target_field == "TareWeight" else "Gross"
        self.status_label.configure(text=f"{label} weight read successfully.", text_color="#2ecc71")

    def _handle_save(self) -> None:
        self.status_label.configure(text="", text_color="#e74c3c")

        machine = self._get_selected_machine()

        try:
            tare_weight = self._parse_weight("TareWeight") or 0
            gross_weight = self._parse_weight("GrossWeight") or 0
            if tare_weight <= 0 and gross_weight <= 0:
                raise ValueError("Enter at least tare or gross weight.")
            if tare_weight > 0 and gross_weight > 0 and gross_weight < tare_weight:
                raise ValueError("Gross weight must be greater than or equal to tare weight.")
        except ValueError as exc:
            self.status_label.configure(text=str(exc), text_color="#e74c3c")
            return

        data = {
            "MachineId": machine.get("id", "") if machine else "",
            "MachineCode": machine.get("MachineCode", "") if machine else "",
            "MachineName": machine.get("MachineName", "") if machine else "",
            "VehicleNumber": self._get_value("VehicleNumber"),
            "DriverName": self._get_value("DriverName"),
            "Material": self._get_value("Material"),
            "TareWeight": tare_weight,
            "GrossWeight": gross_weight,
            "Remarks": self._get_value("Remarks"),
            "CreatedBy": (
                self._editing_reading.get("CreatedBy", self.created_by)
                if self._editing_reading
                else self.created_by
            ),
        }
        if self._editing_reading:
            data["CreatedAt"] = self._editing_reading.get("CreatedAt", "")

        action = "Updating" if self._editing_reading_id else "Saving"
        self._set_busy(True)
        self.status_label.configure(text=f"{action} weight reading...", text_color="gray")
        threading.Thread(
            target=self._save_reading,
            args=(data, self._editing_reading_id),
            daemon=True,
        ).start()

    def _get_value(self, key: str) -> str:
        field = self._fields[key]
        if isinstance(field, ctk.CTkComboBox):
            return field.get().strip()
        return field.get().strip()

    def _save_reading(self, data: dict[str, Any], reading_id: str | None) -> None:
        try:
            result = self.firebase_service.save_or_update_weight_reading(data, reading_id)
            action = "updated" if reading_id else "saved"
            message = f"Weight reading {action} (ID: {result['id']})."
            self.after(0, lambda: self._on_save_success(message))
        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: self._on_save_error(message))

    def _on_save_success(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.configure(text=message, text_color="#2ecc71")
        self._clear_form()
        self.refresh_data()

    def _on_save_error(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.configure(text=message, text_color="#e74c3c")

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.save_button.configure(state=state)
        self.delete_button.configure(state=state)
        for key, field in self._fields.items():
            if key == "TotalWeight":
                continue
            field.configure(state=state)

    def _clear_form(self) -> None:
        serial_defaults = {
            "BaudRate": "9600",
            "StopBits": "1",
            "Parity": "None",
            "FirstWeighing": "Tare",
        }
        for key, field in self._fields.items():
            if key in {
                "Machine",
                "TotalWeight",
                "ConnectionPort",
                "BaudRate",
                "StopBits",
                "Parity",
                "FirstWeighing",
            }:
                continue
            if isinstance(field, ctk.CTkComboBox):
                continue
            field.delete(0, "end")

        for key, value in serial_defaults.items():
            self._set_field_value(key, value)

        self._editing_reading_id = None
        self._editing_reading = None
        self.save_button.configure(text="Save Weight Reading")
        self.live_weight_label.configure(text="Live Reading: -- kg")
        self._update_total_weight()
