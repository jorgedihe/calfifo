"""Tema dark premium para calfifo. Inspirado en nuconfig/HosTux."""

# Paleta
BG          = "#0f1115"
BG_ELEVATED = "#161a22"
BG_PANEL    = "#1c2230"
BORDER      = "#2a3142"
BORDER_SOFT = "#212635"
TEXT        = "#e6e8ee"
TEXT_DIM    = "#8b93a8"
ACCENT      = "#5b8def"
ACCENT_HOV  = "#7aa0f5"
POSITIVE    = "#28c76f"
NEGATIVE    = "#ea5455"
WARNING     = "#f0b15a"

QSS = f"""
* {{
    font-family: -apple-system, "SF Pro Text", "Inter", "Segoe UI", sans-serif;
    color: {TEXT};
}}

QMainWindow, QWidget#root {{
    background: {BG};
}}

QLabel#h1 {{
    font-size: 22px;
    font-weight: 600;
    color: {TEXT};
    letter-spacing: -0.3px;
}}

QLabel#subtle {{
    color: {TEXT_DIM};
    font-size: 12px;
}}

QLabel#kpiLabel {{
    color: {TEXT_DIM};
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}}

QLabel#kpiValue {{
    font-size: 26px;
    font-weight: 600;
    letter-spacing: -0.5px;
}}

QLabel#kpiValuePos {{
    font-size: 26px;
    font-weight: 600;
    color: {POSITIVE};
}}

QLabel#kpiValueNeg {{
    font-size: 26px;
    font-weight: 600;
    color: {NEGATIVE};
}}

QFrame#kpiCard, QFrame#card {{
    background: {BG_ELEVATED};
    border: 1px solid {BORDER_SOFT};
    border-radius: 10px;
}}

QFrame#dropZone {{
    background: {BG_ELEVATED};
    border: 2px dashed {BORDER};
    border-radius: 12px;
}}

QFrame#dropZoneActive {{
    background: {BG_PANEL};
    border: 2px dashed {ACCENT};
    border-radius: 12px;
}}

QLabel#dropTitle {{
    font-size: 16px;
    font-weight: 500;
    color: {TEXT};
}}

QLabel#dropHint {{
    color: {TEXT_DIM};
    font-size: 12px;
}}

QPushButton {{
    background: {BG_PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 8px 16px;
    color: {TEXT};
    font-size: 13px;
}}
QPushButton:hover {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {TEXT_DIM}; }}

QPushButton#primary {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
    color: white;
    font-weight: 500;
}}
QPushButton#primary:hover {{ background: {ACCENT_HOV}; }}
QPushButton#primary:disabled {{ background: {BG_PANEL}; color: {TEXT_DIM}; border-color: {BORDER}; }}

QTabWidget::pane {{
    background: {BG_ELEVATED};
    border: 1px solid {BORDER_SOFT};
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {TEXT_DIM};
    padding: 8px 18px;
    margin-right: 4px;
    border: none;
    font-size: 13px;
}}
QTabBar::tab:selected {{
    color: {TEXT};
    border-bottom: 2px solid {ACCENT};
}}
QTabBar::tab:hover:!selected {{ color: {TEXT}; }}

QTableView, QTableWidget {{
    background: {BG_ELEVATED};
    alternate-background-color: {BG_PANEL};
    border: none;
    gridline-color: {BORDER_SOFT};
    selection-background-color: {BG_PANEL};
    selection-color: {TEXT};
    font-size: 12px;
}}
QHeaderView::section {{
    background: {BG_ELEVATED};
    color: {TEXT_DIM};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 8px 10px;
    font-size: 11px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
QTableView::item, QTableWidget::item {{ padding: 6px 8px; }}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {TEXT_DIM}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {BORDER};
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ height: 0; }}

QStatusBar {{
    background: {BG};
    color: {TEXT_DIM};
    border-top: 1px solid {BORDER_SOFT};
    font-size: 11px;
}}
"""
