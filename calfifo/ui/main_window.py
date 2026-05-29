"""Ventana principal de calfifo."""

from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..core import (
    FifoReport,
    KrakenCsvError,
    compute_fifo,
    export_closures_csv,
    load_kraken_csv,
)
from .style import NEGATIVE, POSITIVE, QSS, TEXT_DIM


def _fmt_eur(v: float, sign: bool = False) -> str:
    s = f"{v:+.2f}" if sign else f"{v:.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def _fmt_num(v: float, decimals: int = 6) -> str:
    return f"{v:.{decimals}f}".rstrip("0").rstrip(".")


class DropZone(QFrame):
    def __init__(self, on_file):
        super().__init__()
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(160)
        self._on_file = on_file

        v = QVBoxLayout(self)
        v.setAlignment(Qt.AlignCenter)

        title = QLabel("Suelta aquí el CSV de Kraken")
        title.setObjectName("dropTitle")
        title.setAlignment(Qt.AlignCenter)

        hint = QLabel("o haz clic para seleccionarlo  ·  Spot trades export")
        hint.setObjectName("dropHint")
        hint.setAlignment(Qt.AlignCenter)

        v.addWidget(title)
        v.addWidget(hint)

    def mousePressEvent(self, ev):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar CSV de Kraken",
            str(Path.home() / "Downloads"), "CSV (*.csv)"
        )
        if path:
            self._on_file(path)

    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls():
            self.setObjectName("dropZoneActive")
            self.setStyleSheet("")  # forzar repintado
            self.style().unpolish(self)
            self.style().polish(self)
            ev.acceptProposedAction()

    def dragLeaveEvent(self, ev):
        self.setObjectName("dropZone")
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, ev):
        self.setObjectName("dropZone")
        self.style().unpolish(self)
        self.style().polish(self)
        urls = ev.mimeData().urls()
        if urls:
            self._on_file(urls[0].toLocalFile())


class KpiCard(QFrame):
    def __init__(self, label: str, value: str = "—", style: str = "neutral"):
        super().__init__()
        self.setObjectName("kpiCard")
        self.setMinimumHeight(82)
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 12, 16, 12)
        v.setSpacing(4)
        self._label = QLabel(label.upper())
        self._label.setObjectName("kpiLabel")
        self._value = QLabel(value)
        self._set_value_style(style)
        v.addWidget(self._label)
        v.addWidget(self._value)

    def _set_value_style(self, style: str):
        if style == "pos":
            self._value.setObjectName("kpiValuePos")
        elif style == "neg":
            self._value.setObjectName("kpiValueNeg")
        else:
            self._value.setObjectName("kpiValue")
        self._value.style().unpolish(self._value)
        self._value.style().polish(self._value)

    def set_value(self, text: str, style: str = "neutral"):
        self._value.setText(text)
        self._set_value_style(style)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.report: FifoReport | None = None
        self.setWindowTitle("calfifo · FIFO Kraken → Hacienda")
        self.resize(1180, 760)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(24, 22, 24, 18)
        outer.setSpacing(18)

        # Cabecera
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        h1 = QLabel("calfifo")
        h1.setObjectName("h1")
        sub = QLabel("Cálculo FIFO de operaciones spot de Kraken para IRPF")
        sub.setObjectName("subtle")
        title_box.addWidget(h1)
        title_box.addWidget(sub)
        header.addLayout(title_box)
        header.addStretch()

        self.btn_open = QPushButton("Abrir CSV…")
        self.btn_open.clicked.connect(self._pick_file)
        self.btn_export_csv = QPushButton("Exportar resultados CSV")
        self.btn_export_csv.clicked.connect(self._export_csv)
        self.btn_export_csv.setEnabled(False)
        header.addWidget(self.btn_open)
        header.addWidget(self.btn_export_csv)
        outer.addLayout(header)

        # Drop zone
        self.drop = DropZone(self._load_file)
        outer.addWidget(self.drop)

        # KPIs
        kpis = QHBoxLayout()
        kpis.setSpacing(12)
        self.kpi_neto = KpiCard("Resultado neto")
        self.kpi_gan = KpiCard("Ganancias")
        self.kpi_per = KpiCard("Pérdidas")
        self.kpi_fees = KpiCard("Fees pagadas")
        self.kpi_ops = KpiCard("Operaciones / cierres")
        for k in (self.kpi_neto, self.kpi_gan, self.kpi_per, self.kpi_fees, self.kpi_ops):
            kpis.addWidget(k, 1)
        outer.addLayout(kpis)

        # Tabs
        self.tabs = QTabWidget()
        self.tbl_closures = self._build_table(
            ["Cripto", "Fecha compra", "Fecha venta", "Volumen",
             "Precio compra", "Precio venta", "Coste", "Ingreso", "Resultado"]
        )
        self.tbl_per_asset = self._build_table(
            ["Cripto", "Nº cierres", "Coste total", "Ingreso total", "Resultado"]
        )
        self.tbl_open = self._build_table(
            ["Cripto", "Volumen", "Coste base", "Coste medio / ud"]
        )
        self.tabs.addTab(self._wrap(self.tbl_closures), "Detalle FIFO")
        self.tabs.addTab(self._wrap(self.tbl_per_asset), "Resumen por cripto")
        self.tabs.addTab(self._wrap(self.tbl_open), "Posiciones abiertas")
        outer.addWidget(self.tabs, 1)

        # Status bar
        sb = QStatusBar()
        sb.showMessage(f"Listo · v{__version__}")
        self.setStatusBar(sb)

        self.setStyleSheet(QSS)
        self._update_kpis(None)

    def _wrap(self, table: QTableWidget) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(table)
        return w

    def _build_table(self, headers: list[str]) -> QTableWidget:
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(True)
        t.setEditTriggers(QTableWidget.NoEditTriggers)
        t.setSelectionBehavior(QTableWidget.SelectRows)
        t.setShowGrid(False)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        t.horizontalHeader().setStretchLastSection(True)
        return t

    def _pick_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar CSV de Kraken",
            str(Path.home() / "Downloads"), "CSV (*.csv)"
        )
        if path:
            self._load_file(path)

    def _load_file(self, path: str):
        if not path.lower().endswith(".csv"):
            QMessageBox.warning(self, "Formato no soportado",
                                "Solo se aceptan archivos .csv de Kraken spot trades.")
            return
        try:
            trades = load_kraken_csv(path)
            report = compute_fifo(trades, source_file=path)
        except KrakenCsvError as e:
            QMessageBox.critical(self, "Error leyendo CSV", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "Error inesperado", repr(e))
            return

        self.report = report
        self._update_kpis(report)
        self._fill_closures(report)
        self._fill_per_asset(report)
        self._fill_open(report)
        self.btn_export_csv.setEnabled(bool(report.closures))

        msg = (f"{Path(path).name}  ·  {report.n_trades} trades  ·  "
               f"{report.date_from[:10]} → {report.date_to[:10]}")
        if "EUR" not in report.quote_currencies and report.quote_currencies:
            msg += f"  ⚠ quote ≠ EUR ({', '.join(report.quote_currencies)})"
        if report.warnings:
            msg += f"  ⚠ {len(report.warnings)} aviso(s)"
        self.statusBar().showMessage(msg)

        if report.warnings:
            QMessageBox.warning(
                self, "Avisos durante el cálculo",
                "\n\n".join(report.warnings[:10])
                + ("\n\n…" if len(report.warnings) > 10 else "")
            )

    def _update_kpis(self, report: FifoReport | None):
        if report is None:
            self.kpi_neto.set_value("—")
            self.kpi_gan.set_value("—")
            self.kpi_per.set_value("—")
            self.kpi_fees.set_value("—")
            self.kpi_ops.set_value("—")
            return
        neto = report.resultado_neto
        self.kpi_neto.set_value(_fmt_eur(neto, sign=True),
                                "pos" if neto >= 0 else "neg")
        self.kpi_gan.set_value(_fmt_eur(report.total_ganancias, sign=True), "pos")
        self.kpi_per.set_value(_fmt_eur(report.total_perdidas, sign=True), "neg")
        self.kpi_fees.set_value(_fmt_eur(report.fees_total))
        self.kpi_ops.set_value(f"{report.n_trades} / {len(report.closures)}")

    def _fill_closures(self, r: FifoReport):
        t = self.tbl_closures
        t.setRowCount(len(r.closures))
        for i, c in enumerate(r.closures):
            cells = [
                c.asset,
                c.f_compra[:19],
                c.f_venta[:19],
                _fmt_num(c.vol, 8),
                _fmt_num(c.p_compra, 8),
                _fmt_num(c.p_venta, 8),
                _fmt_eur(c.coste),
                _fmt_eur(c.ingreso),
                _fmt_eur(c.ganancia, sign=True),
            ]
            for j, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if j >= 3:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if j == 8:
                    item.setForeground(self.palette().text())
                    f = QFont(); f.setBold(True); item.setFont(f)
                    color = POSITIVE if c.ganancia >= 0 else NEGATIVE
                    item.setData(Qt.ForegroundRole, _qcolor(color))
                t.setItem(i, j, item)

    def _fill_per_asset(self, r: FifoReport):
        rows = sorted(r.por_cripto().items(), key=lambda kv: kv[1]["gan"], reverse=True)
        t = self.tbl_per_asset
        t.setRowCount(len(rows))
        for i, (asset, d) in enumerate(rows):
            cells = [
                asset,
                str(d["n"]),
                _fmt_eur(d["coste"]),
                _fmt_eur(d["ingreso"]),
                _fmt_eur(d["gan"], sign=True),
            ]
            for j, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if j >= 1:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if j == 4:
                    f = QFont(); f.setBold(True); item.setFont(f)
                    item.setFont(f)
                    color = POSITIVE if d["gan"] >= 0 else NEGATIVE
                    item.setData(Qt.ForegroundRole, _qcolor(color))
                t.setItem(i, j, item)

    def _fill_open(self, r: FifoReport):
        t = self.tbl_open
        t.setRowCount(len(r.open_positions))
        for i, o in enumerate(r.open_positions):
            cells = [
                o.asset,
                _fmt_num(o.vol, 8),
                _fmt_eur(o.coste_base),
                _fmt_num(o.coste_medio, 10),
            ]
            for j, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if j >= 1:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                t.setItem(i, j, item)

    def _export_csv(self):
        if not self.report:
            return
        default = Path(self.report.source_file).with_name(
            Path(self.report.source_file).stem + "_FIFO.csv"
        ) if self.report.source_file else Path.home() / "calfifo_resultados.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar resultados FIFO",
            str(default), "CSV (*.csv)"
        )
        if not path:
            return
        try:
            export_closures_csv(self.report, path)
            QMessageBox.information(self, "Exportado",
                                    f"Resultados FIFO guardados en:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Error al exportar", repr(e))


def _qcolor(hex_color: str):
    from PyQt5.QtGui import QColor
    return QColor(hex_color)


def run():
    import sys
    app = QApplication(sys.argv)
    app.setApplicationName("calfifo")
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())
