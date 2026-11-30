"""Wykresy do raportu midterm (SVG, wektorowe).

Uruchomienie z katalogu głównego repozytorium (po src/preprocessing.py i src/modeling.py):
    python reports/midterm/wykresy.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)

plt.rcParams.update({"figure.dpi": 150, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "svg.fonttype": "none"})
GREY, TEAL = "#8896a6", "#147d74"
fmt_k = mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", " "))

d = pd.read_csv(ROOT / "data/processed/warszawa_mieszkania_clean.csv", low_memory=False)

# 1. Mediana ceny za m² wg dzielnic
med = d.groupby("district")["cena_m2"].median().sort_values()
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh(med.index, med.values, color=TEAL)
ax.set(title="Mediana ceny za m² według dzielnic (2023–2026)", xlabel="Cena za m² [zł]")
ax.xaxis.set_major_formatter(fmt_k)
fig.tight_layout(); fig.savefig(OUT / "dzielnice.svg"); fig.savefig(OUT / "dzielnice.pdf"); plt.close(fig)

# 2. Mediana ceny za m² wg odległości od metra
order = ["< 500 m", "500–1000 m", "1–2 km", "2–4 km", "> 4 km"]
strefy = d.groupby("strefa_metro")["cena_m2"].median().reindex(order)
fig, ax = plt.subplots(figsize=(7, 3.6))
ax.bar(strefy.index, strefy.values, color=TEAL)
ax.set(title="Mediana ceny za m² a odległość od stacji metra",
       xlabel="Odległość od najbliższej stacji metra", ylabel="Cena za m² [zł]")
ax.yaxis.set_major_formatter(fmt_k)
fig.tight_layout(); fig.savefig(OUT / "metro.svg"); fig.savefig(OUT / "metro.pdf"); plt.close(fig)

# 3. Trend kwartalny – mediana ceny za m² wg rynku
g = d.groupby(["kwartal", "rynek"])["cena_m2"]
kw = g.median().unstack().where(g.size().unstack() >= 100)  # pomijamy kwartały z < 100 transakcjami (2026Q3: dane do 4.08)
kw = kw.dropna(how="all")
fig, ax = plt.subplots(figsize=(7, 3.6))
for col, color in zip(kw.columns, [TEAL, GREY]):
    ax.plot(kw.index, kw[col], marker="o", ms=3, color=color, label=col)
ax.set(title="Mediana ceny za m² w kolejnych kwartałach", xlabel="Kwartał", ylabel="Cena za m² [zł]")
ax.yaxis.set_major_formatter(fmt_k)
ax.tick_params(axis="x", rotation=45)
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(OUT / "trend.svg"); fig.savefig(OUT / "trend.pdf"); plt.close(fig)

# 4. MAE modeli – wariant podstawowy vs rozszerzony
w = pd.read_csv(ROOT / "reports/wyniki_modeli.csv")
mae = w[w["Wariant"] != "—"].pivot(index="Model", columns="Wariant", values="MAE (zł)") / 1000
baseline = w.loc[w["Wariant"] == "—", "MAE (zł)"].iloc[0] / 1000
fig, ax = plt.subplots(figsize=(7, 3.4))
mae[["Podstawowy", "Rozszerzony"]].plot.barh(ax=ax, color=[GREY, TEAL], width=0.7, legend=False)
handles = ax.containers
ax.axvline(baseline, color="#b3261e", ls="--", lw=1)
ax.text(baseline - 4, 2.45, f"baseline (mediana): {baseline:.0f} tys. zł", color="#b3261e", fontsize=8.5, ha="right")
ax.set(title="Błąd wyceny (MAE) na transakcjach z 2025 r.", xlabel="MAE [tys. zł]", ylabel="")
ax.set_xlim(0, baseline * 1.08)
ax.legend(handles, ["Cechy podstawowe", "+ lokalizacja i otoczenie"], frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(OUT / "mae.svg"); fig.savefig(OUT / "mae.pdf"); plt.close(fig)

print("Zapisano:", ", ".join(sorted(p.name for p in OUT.glob("*.*"))))
