"""Wykresy do raportu midterm (SVG i PDF, wektorowe; mapa cen jako PNG).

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
                     "axes.spines.right": False, "svg.fonttype": "path", "svg.hashsalt": "zpa"})
GREY, TEAL = "#8896a6", "#147d74"
fmt_k = mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", " "))

d = pd.read_csv(ROOT / "data/processed/warszawa_mieszkania_clean.csv", low_memory=False)



def zapisz(fig, nazwa):
    """Zapis wykresu do SVG i PDF bez daty w metadanych (pliki powtarzalne)."""
    fig.tight_layout()
    fig.savefig(OUT / f"{nazwa}.svg", metadata={"Date": None})
    fig.savefig(OUT / f"{nazwa}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def rozstep(ax, g, poziomo):
    """Mediana (punkt), rozstęp międzykwartylowy Q1–Q3 (odcinek) i liczebność grupy N."""
    q = g.quantile([.25, .5, .75]).unstack()
    n = g.size()
    for i, k in enumerate(q.index):
        q1, me, q3 = q.loc[k]
        if poziomo:
            ax.plot([q1, q3], [i, i], color="#a9d1cd", lw=7, solid_capstyle="butt")
            ax.plot(me, i, "o", color=TEAL, ms=6)
        else:
            ax.plot([i, i], [q1, q3], color="#a9d1cd", lw=22, solid_capstyle="butt")
            ax.plot(i, me, "o", color=TEAL, ms=7)
    etykiety = [f"{k} (N = {n[k]:,})".replace(",", " ") if poziomo else f"{k}\nN = {n[k]:,}".replace(",", " ")
                for k in q.index]
    (ax.set_yticks if poziomo else ax.set_xticks)(range(len(q)), etykiety)


# 1. Cena za m² wg dzielnic
med = d.groupby("district")["cena_m2"].median().sort_values()
fig, ax = plt.subplots(figsize=(7, 5.2))
rozstep(ax, d.groupby(pd.Categorical(d["district"], med.index, ordered=True), observed=True)["cena_m2"], True)
ax.set(title="Cena za m² według dzielnic (2023–2026): mediana i Q1–Q3", xlabel="Cena za m² [zł]")
ax.xaxis.set_major_formatter(fmt_k)
zapisz(fig, "dzielnice")

# 2. Cena za m² wg odległości od metra
order = ["< 500 m", "500–1000 m", "1–2 km", "2–4 km", "> 4 km"]
fig, ax = plt.subplots(figsize=(7, 3.8))
rozstep(ax, d.groupby(pd.Categorical(d["strefa_metro"], order, ordered=True), observed=True)["cena_m2"], False)
ax.set(title="Cena za m² a odległość od stacji metra: mediana i Q1–Q3",
       xlabel="Odległość od najbliższej stacji metra", ylabel="Cena za m² [zł]")
ax.set_xlim(-.6, len(order) - .4)
ax.yaxis.set_major_formatter(fmt_k)
zapisz(fig, "metro")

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
if kw.index[-1] == "2026Q2":
    ax.axvspan(len(kw) - 1.5, len(kw) - .5, color="#f0e2c8", lw=0, zorder=0)
    ax.text(len(kw) - .55, ax.get_ylim()[0], "niepełny\nkwartał ", fontsize=8, ha="right", va="bottom", color="#7a5a14")
ax.legend(frameon=False)
zapisz(fig, "trend")

# 4. MAE modeli – trzy warianty cech
w = pd.read_csv(ROOT / "reports/wyniki_modeli.csv")
mae = w[w["Wariant"] != "—"].pivot(index="Model", columns="Wariant", values="MAE (zł)") / 1000
baseline = w.loc[w["Wariant"] == "—", "MAE (zł)"].iloc[0] / 1000
fig, ax = plt.subplots(figsize=(7, 4))
mae[["Podstawowy", "Pośredni", "Rozszerzony"]].plot.barh(ax=ax, color=[GREY, "#74b3ac", TEAL], width=0.75, legend=False)
handles = ax.containers[:3]
for c in handles:
    ax.bar_label(c, fmt="%.0f", fontsize=8, padding=2)
ax.axvline(baseline, color="#b3261e", ls="--", lw=1)
ax.text(baseline - 4, 1, f"baseline (mediana): {baseline:.0f} tys. zł", color="#b3261e", fontsize=8.5, ha="right")
ax.set(title="Błąd wyceny (MAE) na transakcjach z 2025 r.", xlabel="MAE [tys. zł]", ylabel="")
ax.set_xlim(0, baseline * 1.08)
ax.invert_yaxis()
ax.legend(handles, ["Cechy podstawowe", "+ położenie", "+ infrastruktura (OSM)"], frameon=False,
          loc="upper center", bbox_to_anchor=(.45, -.16), ncol=3)
zapisz(fig, "mae")

# 5. Mapa cen za m² (punkty transakcji, skala obcięta do 5.–95. percentyla)
fig, ax = plt.subplots(figsize=(6.4, 5.8))
v = d.sample(frac=1, random_state=42)
pts = ax.scatter(v["longitude"], v["latitude"], c=v["cena_m2"], s=2, lw=0, cmap="viridis",
                 vmin=d["cena_m2"].quantile(.05), vmax=d["cena_m2"].quantile(.95))
ax.set_aspect(1 / 0.612)  # cos(52,23°)
ax.set(title="Cena za m² według położenia (2023–2026)", xlabel="Długość geograficzna [°]",
       ylabel="Szerokość geograficzna [°]")
fig.colorbar(pts, ax=ax, label="Cena za m² [zł]", format=fmt_k, shrink=.8, extend="both")
fig.tight_layout(); fig.savefig(OUT / "mapa.png", dpi=200); plt.close(fig)

print("Zapisano:", ", ".join(sorted(p.name for p in OUT.glob("*.*"))))
