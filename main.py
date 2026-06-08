"""Weighbridge desktop application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _ensure_dependencies() -> None:
    missing: list[str] = []
    for package, pip_name in (
        ("customtkinter", "customtkinter"),
        ("firebase_admin", "firebase-admin"),
    ):
        try:
            __import__(package)
        except ModuleNotFoundError:
            missing.append(pip_name)

    if not missing:
        return

    venv_python = ROOT / ".venv" / "Scripts" / "python.exe"
    raise SystemExit(
        "Missing packages: "
        + ", ".join(missing)
        + f'\nInstall: "{venv_python}" -m pip install -r requirements.txt'
    )


_ensure_dependencies()

import customtkinter as ctk

from src.ui.main_window import MainWindow


def main() -> None:
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
