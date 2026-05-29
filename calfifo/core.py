"""Motor FIFO para exports de Kraken spot trades.

Reglas fiscales (Hacienda, IRPF):
- Coste de adquisición = importe en EUR + fee de la compra.
- Valor de transmisión = importe en EUR - fee de la venta.
- FIFO: cada venta cierra primero los lotes más antiguos del mismo activo.
"""

from __future__ import annotations

import csv
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


KRAKEN_COLUMNS = {"txid", "pair", "time", "type", "price", "cost", "fee", "vol"}


@dataclass
class Trade:
    time: str
    pair: str
    type: str
    price: float
    cost: float
    fee: float
    vol: float

    @property
    def asset(self) -> str:
        return self.pair.split("/")[0]

    @property
    def quote(self) -> str:
        return self.pair.split("/")[1] if "/" in self.pair else ""


@dataclass
class Lot:
    asset: str
    vol_remaining: float
    unit_cost: float
    time: str
    price: float


@dataclass
class Closure:
    asset: str
    f_compra: str
    f_venta: str
    vol: float
    p_compra: float
    p_venta: float
    coste: float
    ingreso: float
    ganancia: float


@dataclass
class OpenPosition:
    asset: str
    vol: float
    coste_base: float

    @property
    def coste_medio(self) -> float:
        return self.coste_base / self.vol if self.vol else 0.0


@dataclass
class FifoReport:
    closures: list[Closure] = field(default_factory=list)
    open_positions: list[OpenPosition] = field(default_factory=list)
    fees_total: float = 0.0
    warnings: list[str] = field(default_factory=list)
    source_file: str = ""
    n_trades: int = 0
    date_from: str = ""
    date_to: str = ""
    quote_currencies: set[str] = field(default_factory=set)

    @property
    def total_ganancias(self) -> float:
        return sum(c.ganancia for c in self.closures if c.ganancia >= 0)

    @property
    def total_perdidas(self) -> float:
        return sum(c.ganancia for c in self.closures if c.ganancia < 0)

    @property
    def resultado_neto(self) -> float:
        return sum(c.ganancia for c in self.closures)

    def por_cripto(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for c in self.closures:
            d = out.setdefault(c.asset, {"n": 0, "coste": 0.0, "ingreso": 0.0, "gan": 0.0})
            d["n"] += 1
            d["coste"] += c.coste
            d["ingreso"] += c.ingreso
            d["gan"] += c.ganancia
        return out


class KrakenCsvError(Exception):
    pass


def load_kraken_csv(path: str | Path) -> list[Trade]:
    """Carga el CSV de spot trades de Kraken y valida columnas mínimas."""
    p = Path(path)
    with p.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise KrakenCsvError("CSV vacío o sin cabecera.")
        missing = KRAKEN_COLUMNS - set(reader.fieldnames)
        if missing:
            raise KrakenCsvError(
                "El CSV no parece de Kraken spot trades. "
                f"Faltan columnas: {sorted(missing)}"
            )
        trades: list[Trade] = []
        for i, row in enumerate(reader, start=2):
            try:
                trades.append(
                    Trade(
                        time=row["time"],
                        pair=row["pair"],
                        type=row["type"].lower(),
                        price=float(row["price"]),
                        cost=float(row["cost"]),
                        fee=float(row["fee"]),
                        vol=float(row["vol"]),
                    )
                )
            except (ValueError, KeyError) as e:
                raise KrakenCsvError(f"Error en línea {i}: {e}") from e
    return trades


def compute_fifo(trades: Iterable[Trade], source_file: str = "") -> FifoReport:
    """Calcula el FIFO de una lista de trades de Kraken.

    Solo procesa pares contra una moneda fiat común (típicamente EUR). Si hay
    otras quote currencies, se incluyen en el aviso pero también se procesan
    como si fuesen fiat (Hacienda exige conversión a EUR; el usuario tendría
    que ajustar si hay USD/GBP).
    """
    trades = sorted(trades, key=lambda t: t.time)

    lots: dict[str, deque[Lot]] = defaultdict(deque)
    closures: list[Closure] = []
    warnings: list[str] = []
    fees_total = 0.0
    quotes: set[str] = set()

    for t in trades:
        quotes.add(t.quote)
        fees_total += t.fee

        if t.type == "buy":
            base_total = t.cost + t.fee
            unit_cost = base_total / t.vol if t.vol else 0.0
            lots[t.asset].append(
                Lot(asset=t.asset, vol_remaining=t.vol, unit_cost=unit_cost,
                    time=t.time, price=t.price)
            )

        elif t.type == "sell":
            vol_pendiente = t.vol
            ingreso_neto_unitario = (t.cost - t.fee) / t.vol if t.vol else 0.0

            while vol_pendiente > 1e-18 and lots[t.asset]:
                lote = lots[t.asset][0]
                v = min(lote.vol_remaining, vol_pendiente)
                coste_consumido = v * lote.unit_cost
                ingreso_consumido = v * ingreso_neto_unitario
                ganancia = ingreso_consumido - coste_consumido
                closures.append(
                    Closure(
                        asset=t.asset,
                        f_compra=lote.time,
                        f_venta=t.time,
                        vol=v,
                        p_compra=lote.unit_cost,
                        p_venta=ingreso_neto_unitario,
                        coste=coste_consumido,
                        ingreso=ingreso_consumido,
                        ganancia=ganancia,
                    )
                )
                lote.vol_remaining -= v
                vol_pendiente -= v
                if lote.vol_remaining < 1e-18:
                    lots[t.asset].popleft()

            if vol_pendiente > 1e-9:
                warnings.append(
                    f"Venta sin stock previo: {t.asset} {vol_pendiente:.8f} "
                    f"({t.time}). Puede indicar que faltan trades anteriores."
                )
        else:
            warnings.append(f"Tipo de operación desconocido: {t.type!r} en {t.time}")

    open_positions: list[OpenPosition] = []
    for asset, ls in lots.items():
        vol = sum(l.vol_remaining for l in ls)
        if vol < 1e-9:
            continue
        coste = sum(l.vol_remaining * l.unit_cost for l in ls)
        open_positions.append(OpenPosition(asset=asset, vol=vol, coste_base=coste))
    open_positions.sort(key=lambda o: o.asset)

    return FifoReport(
        closures=closures,
        open_positions=open_positions,
        fees_total=fees_total,
        warnings=warnings,
        source_file=source_file,
        n_trades=len(trades),
        date_from=trades[0].time if trades else "",
        date_to=trades[-1].time if trades else "",
        quote_currencies=quotes,
    )


def export_closures_csv(report: FifoReport, path: str | Path) -> None:
    p = Path(path)
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["Cripto", "Fecha compra", "Fecha venta", "Volumen",
             "Precio compra (€/ud)", "Precio venta neto (€/ud)",
             "Coste (€)", "Ingreso neto (€)", "Resultado (€)"]
        )
        for c in report.closures:
            w.writerow(
                [c.asset, c.f_compra, c.f_venta, f"{c.vol:.10f}",
                 f"{c.p_compra:.10f}", f"{c.p_venta:.10f}",
                 f"{c.coste:.4f}", f"{c.ingreso:.4f}", f"{c.ganancia:.4f}"]
            )
