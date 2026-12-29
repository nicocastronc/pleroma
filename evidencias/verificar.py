"""Rehace las cuentas de la noche con la placa real a partir del CSV publicado.

Uso: python3 evidencias/verificar.py   (solo biblioteca estándar)
"""
import csv
import statistics
from datetime import datetime
from pathlib import Path

ARCHIVO = Path(__file__).parent / "datos" / "2026-12-24-placa-mqtt-noche.csv"
CADA_S = 10

series = {}
with ARCHIVO.open(encoding="utf-8") as f:
    for fila in csv.DictReader(f):
        hora = datetime.strptime(fila["medida_en"][:19], "%Y-%m-%d %H:%M:%S")
        fraccion = fila["medida_en"][19:].split("-")[0]
        segundos = hora.timestamp() + float("0" + fraccion if fraccion else 0)
        series.setdefault(fila["magnitud"], []).append((segundos, fila["secuencia"]))

for nombre, lecturas in series.items():
    lecturas.sort()
    horas = [h for h, _ in lecturas]
    pasos = [b - a for a, b in zip(horas, horas[1:])]
    esperadas = round((horas[-1] - horas[0]) / CADA_S) + 1
    repetidas = len(lecturas) - len(set(lecturas))
    print(
        f"{nombre}: {len(lecturas)} guardadas de {esperadas} esperadas, "
        f"{repetidas} repetidas, intervalo {min(pasos):.3f} a {max(pasos):.2f} s "
        f"(mediana {statistics.median(pasos):.2f})"
    )

print("total:", sum(len(v) for v in series.values()))
