# Predykcja cen transakcyjnych mieszkań w Warszawie

**Zespołowy Projekt Analityczny 2026/27 · Zespół 6: S.P.O.R.T.**

Czy dokładna lokalizacja i infrastruktura otoczenia (metro, centrum, sklepy, parki, szkoły, przystanki)
poprawiają przewidywanie ceny mieszkania ponad to, co mówią metraż, liczba izb, piętro, dzielnica i rodzaj rynku?
Pracujemy na **87 191 rzeczywistych transakcjach** z Rejestru Cen Nieruchomości (Warszawa, 2023–2026)
połączonych z danymi OpenStreetMap.

## Zespół i role

| Osoba | Rola | Główny wkład |
|---|---|---|
| Dawid Zemanek | Analityk / koordynator repozytorium | czyszczenie danych, EDA, dokumentacja |
| Mateusz Ozga | Data Engineer | pobranie RCN (WFS) i OSM, cechy przestrzenne |
| Maksymilian Wrześniewski | ML Engineer | modele predykcyjne, walidacja |

Klient: prowadząca (dr Bogna Zacny).

## Pytanie badawcze i wyniki w skrócie

Pełna koncepcja, hipotezy i kryterium sukcesu: [`docs/koncepcja.md`](docs/koncepcja.md).

Wyniki na **niezależnym roku testowym 2025** (trening 2023–2024), `python src/modeling.py`:

| Model | Cechy podstawowe – MAE | + lokalizacja i otoczenie – MAE | Zmiana |
|---|---|---|---|
| Baseline (mediana) | 308 762 zł | – | – |
| Ridge | 180 388 zł | 180 595 zł | −0,1% |
| Random Forest | 144 635 zł | **126 021 zł** (R² = 0,825) | **−12,9%** |
| Gradient boosting | 141 796 zł | 126 428 zł (R² = 0,824) | −10,8% |

Dane o lokalizacji i otoczeniu obniżają błąd wyceny o 11–13% w modelach nieliniowych.

## Struktura repozytorium

```
data/
  raw/warszawa_mieszkania_full.csv        surowe dane RCN + OSM (89 738 rekordów, nie modyfikujemy)
  processed/warszawa_mieszkania_clean.csv zbiór oczyszczony (87 191 rekordów)
docs/
  koncepcja.md          pytanie badawcze, hipotezy, kryterium sukcesu, historia zmian
  dane.md               źródła danych i plan pozyskania
  jakosc_danych.md      raport jakości danych (problemy i działania, [DONE])
  slownik_zmiennych.md  opis wszystkich kolumn i cech
notebooks/
  01_pozyskanie_danych.ipynb  pobieranie RCN (WFS) i OSM, cechy przestrzenne
  02_czyszczenie_eda.ipynb    audyt, czyszczenie i analiza eksploracyjna
  03_modelowanie.ipynb        baseline + 3 modele, porównanie wariantów cech
src/
  preprocessing.py      odtwarzalny pipeline czyszczenia (data/raw → data/processed)
  modeling.py           trening i ocena modeli → reports/wyniki_modeli.csv
reports/                raporty (midterm, końcowy) i wyniki modeli
team-log/               notatki ze spotkań zespołu
```

## Jak uruchomić

Wymagany Python ≥ 3.10.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/preprocessing.py      # data/raw → data/processed (deterministyczne)
python src/modeling.py           # metryki → reports/wyniki_modeli.csv
```

Notebooki uruchamiamy z katalogu `notebooks/` (ścieżki są względne). Notebook 01 pobiera dane od nowa
z publicznych API – trwa długo i nie jest potrzebny do odtworzenia analizy, bo surowy wynik jest w `data/raw/`.

## Dane

- **Rejestr Cen Nieruchomości** (GUGiK, usługa WFS Geoportalu) – transakcje lokali mieszkalnych, TERYT 1465, 2023–2026
- **OpenStreetMap / Overpass API** – sklepy, parki, szkoły, przystanki, stacje metra (© OpenStreetMap contributors, ODbL)
- **Granice dzielnic Warszawy** – usługa ArcGIS REST

Szczegóły: [`docs/dane.md`](docs/dane.md).

## Narzędzia i organizacja

- Python: pandas, NumPy, scikit-learn, GeoPandas, OSMnx, pyproj, matplotlib, seaborn; Jupyter / Google Colab / VS Code
- Repozytorium i wersjonowanie: GitHub; zadania: GitHub Issues
- Komunikacja: Discord
- Dokumentacja spotkań: [`team-log/`](team-log/)
- Plan dalszy: MLflow (tracking eksperymentów), SHAP (interpretacja), Quarto (raporty PDF)
