"""Modelowanie cen transakcyjnych mieszkań w Warszawie.

Schemat walidacji (ustalony przed oceną modeli):
  * trening: transakcje z lat 2023–2024, test: cały rok 2025 (podział czasowy,
    bez losowego mieszania, aby nie przewidywać przeszłości na podstawie przyszłości),
  * rok 2026 pominięty jako niepełny,
  * metryki: MAE, RMSE, R², MAPE oraz MedAE (mediana błędu, odporna na skośny rozkład cen).

Porównujemy trzy warianty cech:
  * Podstawowy  – parametry lokalu, dzielnica, rodzaj rynku,
  * Pośredni    – podstawowy + dokładne położenie (współrzędne, odległość od centrum),
  * Rozszerzony – pośredni + infrastruktura z OSM (metro, sklepy, parki, szkoły, przystanki).
Różnica Pośredni–Podstawowy to efekt położenia, a Rozszerzony–Pośredni to efekt infrastruktury.

Uruchomienie (z katalogu głównego repozytorium, po src/preprocessing.py):
    python src/modeling.py
Wyniki trafiają do reports/wyniki_modeli.csv.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import (mean_absolute_error, mean_absolute_percentage_error,
                             mean_squared_error, median_absolute_error, r2_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "warszawa_mieszkania_clean.csv"
OUT = ROOT / "reports" / "wyniki_modeli.csv"
RANDOM_STATE = 42

TARGET = "cena_lokalu"
PODSTAWOWE = ["LOK_POW_UZYT", "liczba_izb", "LOK_NR_KOND", "czas"]
POLOZENIE = ["latitude", "longitude", "distance_center_km"]
INFRASTRUKTURA = ["distance_metro_m", "shops_500m", "parks_1000m", "schools_1000m", "bus_stops_500m"]
KATEGORIE = ["district", "rynek"]
WARIANTY = {"Podstawowy": PODSTAWOWE,
            "Pośredni": PODSTAWOWE + POLOZENIE,
            "Rozszerzony": PODSTAWOWE + POLOZENIE + INFRASTRUKTURA}

MODELE = {
    "Ridge": Ridge(),
    "Random Forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=4, max_features=0.8,
                                           random_state=RANDOM_STATE, n_jobs=-1),
    "Gradient boosting": HistGradientBoostingRegressor(max_iter=250, early_stopping=False,
                                                       random_state=RANDOM_STATE),
}


def prepare(path: Path = DATA) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Wczytanie danych, odfiltrowanie lat i błędnych dzielnic, podział czasowy."""
    dane = pd.read_csv(path, low_memory=False)
    daty = pd.to_datetime(dane["DOK_DATA"], errors="raise")
    dane = dane.loc[daty.dt.year.between(2023, 2025)].copy()
    dzielnica = dane["district"].astype("string").str.strip()
    poprawna = dzielnica.notna() & dzielnica.ne("") & ~dzielnica.str.fullmatch(r"\d+")
    dane = dane.loc[poprawna].copy()
    dane["czas"] = daty.loc[dane.index].map(pd.Timestamp.toordinal)
    for kol in WARIANTY["Rozszerzony"] + ["LOK_LICZBA_IZB"]:
        dane[kol] = pd.to_numeric(dane[kol], errors="coerce")
    rok = daty.loc[dane.index].dt.year
    return dane, rok.isin([2023, 2024]), rok.eq(2025)


def metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict:
    return {"MAE (zł)": mean_absolute_error(y_true, y_pred),
            "RMSE (zł)": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "R²": r2_score(y_true, y_pred),
            "MAPE (%)": 100 * mean_absolute_percentage_error(y_true, y_pred),
            "MedAE (zł)": median_absolute_error(y_true, y_pred)}


def preprocessor(liczbowe: list[str]) -> ColumnTransformer:
    """Imputacja medianą + skalowanie liczb, one-hot dla kategorii (dopasowane tylko na treningu)."""
    return ColumnTransformer([
        ("liczby", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), liczbowe),
        ("kategorie", OneHotEncoder(handle_unknown="ignore", sparse_output=False), KATEGORIE),
    ])


def fit_pipeline(dane: pd.DataFrame, maska: pd.Series, liczbowe: list[str], model):
    """Preprocessing + model dopasowane wyłącznie na wierszach wskazanych maską."""
    pipe = make_pipeline(preprocessor(liczbowe), clone(model))
    return pipe.fit(dane.loc[maska, liczbowe + KATEGORIE], dane.loc[maska, TARGET])


def run(path: Path = DATA, out: Path = OUT) -> pd.DataFrame:
    dane, trening, test = prepare(path)
    y_train, y_test = dane.loc[trening, TARGET], dane.loc[test, TARGET]
    print(f"Trening (2023–2024): {trening.sum():,} | Test (2025): {test.sum():,}")

    wyniki = [{"Model": "Baseline (mediana)", "Wariant": "—",
               **metrics(y_test, np.full(len(y_test), y_train.median()))}]
    for wariant, liczbowe in WARIANTY.items():
        kolumny = liczbowe + KATEGORIE
        for nazwa, model in MODELE.items():
            pipe = fit_pipeline(dane, trening, liczbowe, model)
            wyniki.append({"Model": nazwa, "Wariant": wariant,
                           **metrics(y_test, pipe.predict(dane.loc[test, kolumny]))})

    tabela = pd.DataFrame(wyniki)
    out.parent.mkdir(parents=True, exist_ok=True)
    tabela.round(3).to_csv(out, index=False)
    print(tabela.round({"MAE (zł)": 0, "RMSE (zł)": 0, "R²": 3, "MAPE (%)": 1, "MedAE (zł)": 0}).to_string(index=False))

    mae = tabela[tabela["Wariant"] != "—"].pivot(index="Model", columns="Wariant", values="MAE (zł)")
    zmiana = pd.DataFrame({
        "położenie": 100 * (1 - mae["Pośredni"] / mae["Podstawowy"]),
        "infrastruktura": 100 * (1 - mae["Rozszerzony"] / mae["Pośredni"]),
        "razem": 100 * (1 - mae["Rozszerzony"] / mae["Podstawowy"])})
    print("\nSpadek MAE po dodaniu cech (%):")
    print(zmiana.round(1).to_string())
    return tabela


if __name__ == "__main__":
    run()
