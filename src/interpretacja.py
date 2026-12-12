"""Interpretacja wybranego modelu (Gradient boosting, wariant rozszerzony) i analizy uzupełniające.

1. SHAP na próbie transakcji testowych z 2025 r. – średni bezwzględny wpływ cech w złotych.
2. Błąd modelu według dzielnic.
3. Test hipotezy H3: cena za m² na rynku pierwotnym i wtórnym (Mann–Whitney w dzielnicach, korekta Holma).
4. Ile transakcji testowych leży w punkcie znanym ze zbioru treningowego i czy zmienia to błąd.

Uruchomienie (z katalogu głównego repozytorium, po src/preprocessing.py):
    python src/interpretacja.py
Wyniki: reports/interpretacja/.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "zpa"  # powtarzalne pliki SVG
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from scipy.stats import mannwhitneyu

from modeling import (DATA, INFRASTRUKTURA, KATEGORIE, MODELE, POLOZENIE, RANDOM_STATE, ROOT, TARGET,
                      WARIANTY, fit_pipeline, prepare)

OUT = ROOT / "reports" / "interpretacja"
N_SHAP = 3000
CECHY = WARIANTY["Rozszerzony"]
ETYKIETY = {"LOK_POW_UZYT": "powierzchnia", "liczba_izb": "liczba izb", "LOK_NR_KOND": "kondygnacja",
            "czas": "data transakcji", "latitude": "szerokość geogr.", "longitude": "długość geogr.",
            "distance_center_km": "odległość od centrum", "distance_metro_m": "odległość od metra",
            "shops_500m": "sklepy (500 m)", "parks_1000m": "parki (1 km)", "schools_1000m": "szkoły (1 km)",
            "bus_stops_500m": "przystanki (500 m)", "district": "dzielnica", "rynek": "rodzaj rynku"}


def wartosci_shap(pipe, probka: pd.DataFrame) -> pd.DataFrame:
    """Wartości SHAP w złotych; kolumny one-hot sumowane do jednej cechy."""
    prep, model = pipe[0], pipe[-1]
    X = prep.transform(probka[CECHY + KATEGORIE])
    sv = shap.TreeExplainer(model).shap_values(X)
    kody = prep.named_transformers_["kategorie"].categories_
    grupy = CECHY + [k for k, wartosci in zip(KATEGORIE, kody) for _ in wartosci]
    return pd.DataFrame(sv, columns=grupy, index=probka.index).T.groupby(level=0).sum().T


def test_h3(d: pd.DataFrame) -> pd.DataFrame:
    """Mann–Whitney: cena/m² rynek pierwotny vs wtórny w każdej dzielnicy, p z korektą Holma."""
    wiersze = []
    for dzielnica, g in d.groupby("district"):
        p = g.loc[g["rynek"] == "Rynek pierwotny", "cena_m2"]
        w = g.loc[g["rynek"] == "Rynek wtórny", "cena_m2"]
        u, pv = mannwhitneyu(p, w)
        wiersze.append({"Dzielnica": dzielnica, "n pierwotny": len(p), "n wtórny": len(w),
                        "Mediana pierwotny": p.median(), "Mediana wtórny": w.median(),
                        "Różnica median": p.median() - w.median(),
                        "Korelacja rangowa": 2 * u / (len(p) * len(w)) - 1, "p": pv})
    t = pd.DataFrame(wiersze).sort_values("p").reset_index(drop=True)
    t["p (Holm)"] = (t["p"] * (len(t) - t.index)).cummax().clip(upper=1)
    return t.sort_values("Różnica median")


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    dane, trening, test = prepare()
    pipe = fit_pipeline(dane, trening, CECHY, MODELE["Gradient boosting"])
    t = dane.loc[test].copy()
    t["blad"] = pipe.predict(t[CECHY + KATEGORIE]) - t[TARGET]
    t["blad_abs"] = t["blad"].abs()

    sv = wartosci_shap(pipe, t.sample(N_SHAP, random_state=RANDOM_STATE))
    waznosc = sv.abs().mean().sort_values(ascending=False).rename("Średni |SHAP| (zł)")
    tab = waznosc.to_frame()
    tab["Grupa"] = ["położenie" if c in POLOZENIE + ["district"] else
                    "infrastruktura" if c in INFRASTRUKTURA else "lokal i czas" for c in tab.index]
    tab.round(0).to_csv(OUT / "shap_waznosc.csv", index_label="Cecha")
    print(f"SHAP (próba {N_SHAP} transakcji z 2025 r.):\n{tab.round(0).to_string()}")
    kolory = {"lokal i czas": "#8896a6", "położenie": "#147d74", "infrastruktura": "#d08a1d"}
    w = tab.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.barh([ETYKIETY[c] for c in w.index], w.iloc[:, 0] / 1000, color=[kolory[g] for g in w["Grupa"]])
    ax.set(title="Wpływ cech na wycenę (SHAP, transakcje z 2025 r.)",
           xlabel="Średnia bezwzględna wartość SHAP [tys. zł]")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in kolory.values()], kolory, frameon=False,
              loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "shap_waznosc.svg", metadata={"Date": None})
    plt.close(fig)

    b = t.groupby("district").agg(n=("blad", "size"), MAE=("blad_abs", "mean"),
                                  MedAE=("blad_abs", "median"), sredni_blad=("blad", "mean"),
                                  mediana_ceny=(TARGET, "median"))
    b["MAE jako % mediany"] = 100 * b["MAE"] / b["mediana_ceny"]
    b.sort_values("MAE", ascending=False).round(1).to_csv(OUT / "bledy_dzielnice.csv")
    print(f"\nBłąd według dzielnic (średni błąd > 0 = model zawyża):\n{b.sort_values('MAE').round(0).to_string()}")

    h3 = test_h3(pd.read_csv(DATA, low_memory=False))
    h3.to_csv(OUT / "h3_rynek_dzielnice.csv", index=False, float_format="%.4g")
    print(f"\nH3: istotne różnice (p Holm < 0,05) w {(h3['p (Holm)'] < 0.05).sum()} z {len(h3)} dzielnic\n"
          f"{h3.round(3).to_string(index=False)}")

    pkt = dane["latitude"].round(6).astype(str) + "_" + dane["longitude"].round(6).astype(str)
    znany = pkt[test].isin(set(pkt[trening]))
    print(f"\nTransakcje testowe w punkcie znanym z treningu: {100 * znany.mean():.1f}%")
    for nazwa, maska in (("punkt znany", znany), ("punkt nowy", ~znany)):
        g = t[maska]
        print(f"  {nazwa}: n={len(g):,}, MAE {g['blad_abs'].mean():,.0f} zł, "
              f"MAPE {100 * (g['blad_abs'] / g[TARGET]).mean():.1f}%")
    for wariant in ("Podstawowy", "Pośredni"):
        pr = fit_pipeline(dane, trening, WARIANTY[wariant], MODELE["Gradient boosting"])
        blad = (pr.predict(t[WARIANTY[wariant] + KATEGORIE]) - t[TARGET]).abs()
        print(f"  wariant {wariant}: znany {blad[znany].mean():,.0f} zł, nowy {blad[~znany].mean():,.0f} zł")


if __name__ == "__main__":
    run()
