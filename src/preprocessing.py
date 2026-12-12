"""Pipeline czyszczenia danych RCN (Warszawa, 2023–2026).

Wczytuje surowy zbiór z data/raw/, stosuje reguły jakości opisane
w docs/jakosc_danych.md i zapisuje zbiór gotowy do analizy w data/processed/.

Uruchomienie (z katalogu głównego repozytorium):
    python src/preprocessing.py

Skrypt nie modyfikuje pliku surowego i jest deterministyczny
(brak losowości, ten sam wynik przy każdym uruchomieniu).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "warszawa_mieszkania_full.csv"
PROCESSED = ROOT / "data" / "processed" / "warszawa_mieszkania_clean.csv"

NUM_COLS = ["LOK_CENA_BRUTTO", "NIER_CENA_BRUTTO", "TRAN_CENA_BRUTTO", "LOK_POW_UZYT"]
COLS_TO_DROP = ["SERWIS_RCN", "NIER_POW_GRUNTU", "NIER_OPIS", "LOK_INFO", "TERYT",
                "TRAN_PRZESTRZEN_NAZW", "NIER_RODZAJ", "LOK_FUNKCJA", "warsaw_location_ok"]

# Progi filtrów (uzasadnienie w docs/jakosc_danych.md)
POW_MIN, POW_MAX = 12.0, 350.0          # m²
CENA_MIN = 80_000.0                     # PLN
CENA_M2_MIN, CENA_M2_MAX = 4_000.0, 45_000.0  # PLN/m²
M2_NA_IZBE_MIN = 8.0                    # m² na izbę; mniej = błędna liczba izb


def load_raw(path: Path = RAW) -> pd.DataFrame:
    """Wczytanie surowego CSV (BOM w nagłówku obsłużony przez utf-8-sig)."""
    return pd.read_csv(path, encoding="utf-8-sig", on_bad_lines="warn", low_memory=False)


def to_numeric(series: pd.Series) -> pd.Series:
    """Zamiana tekstu na liczby: przecinek dziesiętny -> kropka, bez spacji."""
    return pd.to_numeric(
        series.astype(str).str.replace(",", ".", regex=False).str.replace(" ", "", regex=False),
        errors="coerce",
    )


def add_price_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Identyfikator aktu, liczba lokali w akcie, cena lokalu i cena za m²."""
    # Deduplikacja po identyfikatorze rekordu RCN PRZED liczeniem lokali w akcie.
    # Zdublowane wiersze sztucznie zawyżają lokali_w_akcie i powodują błędne
    # odrzucenie zwykłych transakcji jednolokalowych w kroku 3 (patrz docs/jakosc_danych.md).
    n = len(df)
    df = df.drop_duplicates(subset="gid").copy()
    if len(df) < n:
        print(f"Usunięto {n - len(df):,} zdublowanych wierszy (ten sam gid)")
    df["DOK_DATA"] = pd.to_datetime(df["DOK_DATA"], errors="coerce")
    for col in NUM_COLS:
        df[col] = to_numeric(df[col])

    df["akt_id"] = (df["DOK_OZNACZENIE"].astype(str) + "_"
                    + df["DOK_DATA"].dt.strftime("%Y-%m-%d") + "_"
                    + df["DOK_TWORCA"].astype(str))
    df["lokali_w_akcie"] = df.groupby("akt_id")["gid"].transform("count")

    # Cena samego lokalu: LOK_CENA_BRUTTO; dla aktów jednolokalowych uzupełniamy z NIER/TRAN
    df["cena_lokalu"] = df["LOK_CENA_BRUTTO"]
    single = df["cena_lokalu"].isna() & (df["lokali_w_akcie"] == 1)
    df.loc[single, "cena_lokalu"] = (df.loc[single, "NIER_CENA_BRUTTO"]
                                     .fillna(df.loc[single, "TRAN_CENA_BRUTTO"]))
    df["cena_m2"] = df["cena_lokalu"] / df["LOK_POW_UZYT"].replace(0, np.nan)
    return df


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sekwencyjne filtry jakości. Zwraca (zbiór oczyszczony, log kroków)."""
    log: list[dict] = []
    n0 = len(df)

    def step(d: pd.DataFrame, name: str) -> pd.DataFrame:
        prev = log[-1]["Pozostalo_wierszy"] if log else n0
        log.append({"Etap_czyszczenia": name, "Pozostalo_wierszy": len(d),
                    "Usunieto_w_kroku": prev - len(d),
                    "Procent_poczatku_%": round(100 * len(d) / n0, 2)})
        return d

    d = step(df, "0. Zbiór surowy")
    d = step(d[(d["TRAN_RODZAJ_TRANS"] == "wolnyRynek")
               & d["TRAN_RODZAJ_RYNKU"].notna()
               & (d["NIER_PRAWO"] == "wlasnoscLokaluWrazZPrawemZwiazanym")],
             "1. Wolny rynek, znany rynek, własność lokalu")
    d = step(d[d["NIER_UDZIAL"] == "1/1"], "2. Pełny udział (1/1)")
    bad_bundle = (d["lokali_w_akcie"] > 1) & (
        d["LOK_CENA_BRUTTO"].isna() | (np.abs(d["cena_lokalu"] - d["TRAN_CENA_BRUTTO"]) < 1))
    d = step(d[~bad_bundle & d["cena_lokalu"].notna()], "3. Niejednoznaczne akty wielolokalowe")
    d = step(d.drop_duplicates(subset=["LOK_ID_LOKALU", "DOK_DATA", "cena_lokalu"]),
             "4. Duplikaty (lokal, data, cena)")
    d = step(d[d["LOK_POW_UZYT"].between(POW_MIN, POW_MAX) & (d["cena_lokalu"] >= CENA_MIN)],
             f"5. Powierzchnia {POW_MIN:g}–{POW_MAX:g} m², cena >= {CENA_MIN:,.0f} zł")
    d = step(d[d["cena_m2"].between(CENA_M2_MIN, CENA_M2_MAX)],
             f"6. Cena/m² {CENA_M2_MIN:,.0f}–{CENA_M2_MAX:,.0f} zł")
    return d.copy(), pd.DataFrame(log)


def fix_rooms(df: pd.DataFrame) -> pd.Series:
    """Liczba izb z wartościami niewiarygodnymi zamienionymi na brak (NaN).

    Brak = 0 izb (kod braku danych) albo mniej niż M2_NA_IZBE_MIN m² na izbę
    (np. 116 izb w lokalu 55,6 m²). Próg względem metrażu zamiast stałego „> 10 izb”,
    bo 11 izb przy 303 m² jest możliwe, a 8 izb przy 35 m² nie.
    """
    izby = pd.to_numeric(df["LOK_LICZBA_IZB"], errors="coerce")
    ok = (izby > 0) & (df["LOK_POW_UZYT"] / izby.where(izby > 0) >= M2_NA_IZBE_MIN)
    return izby.where(ok)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Usunięcie kolumn pustych/stałych i dodanie zmiennych pomocniczych (docs/slownik_zmiennych.md)."""
    df = df.drop(columns=[c for c in COLS_TO_DROP if c in df.columns]).copy()
    df["liczba_izb"] = fix_rooms(df)
    df["rok"] = df["DOK_DATA"].dt.year
    df["kwartal"] = df["DOK_DATA"].dt.to_period("Q").astype(str)
    df["miesiac"] = df["DOK_DATA"].dt.to_period("M").astype(str)
    df["rynek"] = df["TRAN_RODZAJ_RYNKU"].map({"rynekPierwotny": "Rynek pierwotny",
                                               "rynekWtorny": "Rynek wtórny"})
    df["distance_metro_m"] = pd.to_numeric(df["distance_metro_m"], errors="coerce")
    df["strefa_metro"] = pd.cut(df["distance_metro_m"], bins=[0, 500, 1000, 2000, 4000, np.inf],
                                labels=["< 500 m", "500–1000 m", "1–2 km", "2–4 km", "> 4 km"])
    df["kategoria_metrazu"] = pd.cut(
        df["LOK_POW_UZYT"], bins=[0, 35, 50, 70, 100, np.inf],
        labels=["Kawalerki (<35 m²)", "Małe (35–50 m²)", "Średnie (50–70 m²)",
                "Duże (70–100 m²)", "Apartamenty (>100 m²)"])
    return df


def run(raw: Path = RAW, out: Path = PROCESSED) -> pd.DataFrame:
    df = add_price_columns(load_raw(raw))
    df_clean, log = clean(df)
    df_clean = add_features(df_clean)
    out.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(out, index=False)
    print(log.to_string(index=False))
    shown = out.relative_to(ROOT) if out.resolve().is_relative_to(ROOT) else out
    print(f"\nZapisano {shown}: {len(df_clean):,} wierszy, {df_clean.shape[1]} kolumn")
    return df_clean


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=PROCESSED)
    args = parser.parse_args()
    run(args.raw, args.out)
