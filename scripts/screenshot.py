"""Genera screenshots de la app para el README.

Levanta la ventana con datos de sample_data/, espera al renderizado y
guarda PNGs en docs/.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from calfifo.ui.main_window import MainWindow  # noqa: E402

DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
SAMPLE = ROOT / "sample_data" / "kraken_sample.csv"


def grab(win: MainWindow, name: str):
    pix = win.grab()
    out = DOCS / f"{name}.png"
    pix.save(str(out), "PNG")
    print(f"  ✓ {out.relative_to(ROOT)}  ({pix.width()}×{pix.height()})")


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.resize(1280, 820)
    win.show()
    app.processEvents()
    time.sleep(0.2)

    win._load_file(str(SAMPLE))
    app.processEvents()
    time.sleep(0.3)

    # Tab 0 — Detalle FIFO
    win.tabs.setCurrentIndex(0)
    app.processEvents()
    time.sleep(0.2)
    grab(win, "screenshot-detalle")

    # Tab 1 — Resumen por cripto
    win.tabs.setCurrentIndex(1)
    app.processEvents()
    time.sleep(0.2)
    grab(win, "screenshot-resumen")

    # Tab 2 — Posiciones abiertas
    win.tabs.setCurrentIndex(2)
    app.processEvents()
    time.sleep(0.2)
    grab(win, "screenshot-abiertas")

    QTimer.singleShot(50, app.quit)
    app.exec_()


if __name__ == "__main__":
    main()
