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
        ("serial", "pyserial"),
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

from src.services.firebase_connection import LoginResult
from src.ui.login_window import LoginWindow
from src.ui.main_window import MainWindow


class App:
    def run(self) -> None:
        login = LoginWindow(on_login_success=self._open_main)
        login.mainloop()

    def _open_main(self, login_result: LoginResult) -> None:
        main = MainWindow(login_result)
        main.mainloop()


def main() -> None:
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    App().run()


if __name__ == "__main__":
    main()
