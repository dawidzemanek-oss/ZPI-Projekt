"""Eksperymenty modelowe (Spotkanie 6) zapisywane w MLflow.

Każdy eksperyment ma hipotezę i próg ustalone PRZED uruchomieniem. W obrębie eksperymentu
zmieniamy dokładnie jedną rzecz (zestaw cech); dane, podział, modele, hiperparametry
i metryki pozostają te same.

Decyzję podejmujemy na walidacji walk-forward wewnątrz zbioru treningowego (3 kwartały 2024 r.),
a rok 2025 służy wyłącznie do potwierdzenia wyniku.

Uruchomienie (z katalogu głównego repozytorium, po src/preprocessing.py):
    python src/eksperymenty.py
    mlflow ui --backend-store-uri sqlite:///mlflow.db     # podgląd: http://localhost:5000
Zestawienie wszystkich uruchomień trafia do reports/eksperymenty_mlflow.csv.
"""

from __future__ import annotations

import os
import platform

os.environ.setdefault("GIT_PYTHON_REFRESH", "quiet")

import mlflow
import numpy as np
import pandas as pd
import sklearn

from modeling import KATEGORIE, MODELE, ROOT, TARGET, WARIANTY, fit_pipeline, metrics, prepare

TRACKING_URI = f"sqlite:///{ROOT / 'mlflow.db'}"
PROJEKT = "ZPI-SPORT-ceny-mieszkan"
OUT = ROOT / "reports" / "eksperymenty_mlflow.csv"
ALGORYTMY = ["Random Forest", "Gradient boosting"]
FOLDY = ["2024Q2", "2024Q3", "2024Q4"]  # walidacja; trening = wszystko przed danym kwartałem

ROZSZERZONY = WARIANTY["Rozszerzony"]
IZBY_SUROWE = ["LOK_LICZBA_IZB" if c == "liczba_izb" else c for c in ROZSZERZONY]

EKSPERYMENTY = {
    "EXP-1 liczba izb": {
        "hipoteza": ("Zamiana niewiarygodnej liczby izb (0 lub < 8 m² na izbę) na brak danych "
                     "i imputacja medianą obniży MAE o co najmniej 0,5%. Jeśli zysk będzie mniejszy, "
                     "poprawkę zachowamy, o ile MAE nie wzrośnie o więcej niż 0,5% (usuwa błędne dane)."),
        "warianty": {"A: izby surowe": IZBY_SUROWE, "B: izby poprawione": ROZSZERZONY},
        "progi": {("A: izby surowe", "B: izby poprawione"): 0.5},
    },
    "EXP-2 polozenie a infrastruktura": {
        "hipoteza": ("(a) Samo dokładne położenie (współrzędne, odległość od centrum) obniży MAE "
                     "o co najmniej 5% względem cech podstawowych. (b) Infrastruktura z OSM obniży je "
                     "o co najmniej kolejne 2% względem wariantu z położeniem."),
        "warianty": {"A: podstawowy": WARIANTY["Podstawowy"], "B: + położenie": WARIANTY["Pośredni"],
                     "C: + infrastruktura": ROZSZERZONY},
        "progi": {("A: podstawowy", "B: + położenie"): 5.0, ("B: + położenie", "C: + infrastruktura"): 2.0},
    },
}
NAZWY = {"MAE (zł)": "MAE", "RMSE (zł)": "RMSE", "R²": "R2", "MAPE (%)": "MAPE", "MedAE (zł)": "MedAE"}


def ocen(dane: pd.DataFrame, trening: pd.Series, test: pd.Series, cechy: list[str], model) -> dict:
    """Metryki: średnia i odchylenie z walidacji walk-forward oraz wynik na teście 2025."""
    kwartal = pd.to_datetime(dane["DOK_DATA"]).dt.to_period("Q").astype(str)
    foldy = []
    for q in FOLDY:
        pipe = fit_pipeline(dane, kwartal < q, cechy, model)
        val = dane.loc[kwartal == q]
        foldy.append(metrics(val[TARGET], pipe.predict(val[cechy + KATEGORIE])))
    foldy = pd.DataFrame(foldy).rename(columns=NAZWY)
    pipe = fit_pipeline(dane, trening, cechy, model)
    wynik = metrics(dane.loc[test, TARGET], pipe.predict(dane.loc[test, cechy + KATEGORIE]))
    return ({f"val_{k}_mean": v for k, v in foldy.mean().items()}
            | {f"val_{k}_std": v for k, v in foldy.std().items()}
            | {f"test_{NAZWY[k]}": v for k, v in wynik.items()})


def run() -> pd.DataFrame:
    """Uruchamia wszystkie warianty, loguje je do MLflow i wypisuje wnioski."""
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(PROJEKT)
    dane, trening, test = prepare()
    wiersze = []
    for exp, opis in EKSPERYMENTY.items():
        for algorytm in ALGORYTMY:
            for wariant, cechy in opis["warianty"].items():
                model = MODELE[algorytm]
                with mlflow.start_run(run_name=f"{exp} | {algorytm} | {wariant}") as przebieg:
                    mlflow.set_tags({"eksperyment": exp, "wariant": wariant, "hipoteza": opis["hipoteza"]})
                    mlflow.log_params({
                        "algorytm": algorytm, "cechy": ", ".join(cechy + KATEGORIE),
                        "liczba_cech": len(cechy + KATEGORIE), "imputacja": "mediana (trening)",
                        "trening": "2023-2024", "walidacja": "walk-forward " + ", ".join(FOLDY), "test": "2025",
                        "n_trening": int(trening.sum()), "n_test": int(test.sum()),
                        "sklearn": sklearn.__version__, "python": platform.python_version()})
                    mlflow.log_params({f"model__{k}": v for k, v in model.get_params().items() if v is not None})
                    m = ocen(dane, trening, test, cechy, model)
                    mlflow.log_metrics(m)
                wiersze.append({"run_id": przebieg.info.run_id, "Eksperyment": exp, "Model": algorytm,
                                "Wariant": wariant, **m})
                print(f"{exp} | {algorytm:17} | {wariant:20} | walidacja MAE {m['val_MAE_mean']:,.0f}"
                      f" ± {m['val_MAE_std']:,.0f} | test MAE {m['test_MAE']:,.0f}", flush=True)

    tabela = pd.DataFrame(wiersze)
    tabela.round(4).to_csv(OUT, index=False)
    print("\nWeryfikacja hipotez (spadek MAE, %):")
    for exp, opis in EKSPERYMENTY.items():
        for (a, b), prog in opis["progi"].items():
            for algorytm in ALGORYTMY:
                t = tabela[(tabela["Eksperyment"] == exp) & (tabela["Model"] == algorytm)].set_index("Wariant")
                val, tst = (100 * (1 - t.loc[b, k] / t.loc[a, k]) for k in ("val_MAE_mean", "test_MAE"))
                ocena = "potwierdzona" if val >= prog else "odrzucona"
                print(f"  {exp} | {algorytm:17} | {a} -> {b}: walidacja {val:+.2f}, test {tst:+.2f} "
                      f"(próg {prog:.1f}) -> {ocena}")
    return tabela


if __name__ == "__main__":
    run()
