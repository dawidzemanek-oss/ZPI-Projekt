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

| Model (MAE) | Cechy podstawowe | + położenie | + infrastruktura OSM | Zmiana łącznie |
|---|---|---|---|---|
| Baseline (mediana) | 308 762 zł | – | – | – |
| Ridge | 177 236 zł | 178 251 zł | 177 539 zł | −0,2% (gorzej) |
| Random Forest | 144 507 zł | 126 509 zł | 125 941 zł | 12,8% niższy błąd |
| Gradient boosting | 141 079 zł | 125 574 zł | **125 135 zł** (R² = 0,826) | 11,3% niższy błąd |

Dokładniejsza lokalizacja obniża błąd wyceny modeli drzewiastych o 11–13%. Prawie cały zysk daje **samo położenie**
(współrzędne i odległość od centrum); infrastruktura z OSM dodaje na danych z 2025 r. już tylko 0,3–0,4%.

Eksperymenty (hipotezy, walidacja walk-forward, MLflow): [`docs/eksperymenty.md`](docs/eksperymenty.md).
Raport midterm: [`reports/midterm/MT_raport_S.P.O.R.T.pdf`](reports/midterm/MT_raport_S.P.O.R.T.pdf).

## Struktura repozytorium

```
data/
  raw/warszawa_mieszkania_full.csv        surowe dane RCN + OSM (89 738 rekordów, nie modyfikujemy)
  processed/warszawa_mieszkania_clean.csv zbiór oczyszczony (87 191 rekordów; poza gitem – tworzy go src/preprocessing.py)
docs/
  koncepcja.md          pytanie badawcze, hipotezy, kryterium sukcesu, historia zmian
  dane.md               źródła danych i plan pozyskania
  jakosc_danych.md      raport jakości danych (problemy i działania, [DONE])
  slownik_zmiennych.md  opis wszystkich kolumn i cech
  eksperymenty.md       hipotezy, wyniki i wnioski z eksperymentów
notebooks/
  01_pozyskanie_danych.ipynb  pobieranie RCN (WFS) i OSM, cechy przestrzenne
  02_czyszczenie_eda.ipynb    audyt, czyszczenie i analiza eksploracyjna
  03_modelowanie.ipynb        baseline + 3 modele, porównanie trzech wariantów cech
src/
  pobieranie.py         pozyskanie danych z API (RCN, dzielnice, OSM)
  preprocessing.py      odtwarzalny pipeline czyszczenia (data/raw → data/processed)
  modeling.py           trening i ocena modeli → reports/wyniki_modeli.csv
  eksperymenty.py       eksperymenty z hipotezami, zapis w MLflow → reports/eksperymenty_mlflow.csv
  interpretacja.py      SHAP, błędy według dzielnic, test H3 → reports/interpretacja/
reports/                raporty (midterm, końcowy) i wyniki modeli
team-log/               notatki ze spotkań zespołu
```

## Jak uruchomić

Wymagany Python ≥ 3.12 (wersje bibliotek są przypięte w `requirements.txt`).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/preprocessing.py      # data/raw → data/processed (deterministyczne)
python src/modeling.py           # metryki → reports/wyniki_modeli.csv
python src/eksperymenty.py       # eksperymenty → MLflow (mlflow.db)
python src/interpretacja.py      # SHAP i analizy → reports/interpretacja/

mlflow ui --backend-store-uri sqlite:///mlflow.db   # podgląd: http://localhost:5000
```

**Najpierw uruchom `src/preprocessing.py`** – zbiór oczyszczony (~51 MB) nie jest wersjonowany, a korzystają z niego
pozostałe skrypty i notebook 03.

Notebooki uruchamiamy z katalogu `notebooks/` (ścieżki są względne). Notebook 01 pobiera dane od nowa
z publicznych API – trwa długo i nie jest potrzebny do odtworzenia analizy, bo surowy wynik jest w `data/raw/`.

## Dane

- **Rejestr Cen Nieruchomości** (GUGiK, usługa WFS Geoportalu) – transakcje lokali mieszkalnych, TERYT 1465, 2023–2026
- **OpenStreetMap / Overpass API** – sklepy, parki, szkoły, przystanki, stacje metra (© OpenStreetMap contributors, ODbL)
- **Granice dzielnic Warszawy** – usługa ArcGIS REST

Szczegóły: [`docs/dane.md`](docs/dane.md).

## Narzędzia i organizacja

- Python: pandas, NumPy, scikit-learn, MLflow, SHAP, GeoPandas, OSMnx, pyproj, matplotlib, seaborn; Jupyter / Google Colab / VS Code
- Repozytorium i wersjonowanie: GitHub; zadania: GitHub Issues
- Komunikacja: Discord
- Dokumentacja spotkań: [`team-log/`](team-log/)
- Tracking eksperymentów: MLflow (lokalnie); raporty PDF: Quarto
