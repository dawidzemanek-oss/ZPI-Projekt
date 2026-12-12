# Plan i opis danych

Wszystkie dane pozyskujemy samodzielnie z publicznych usług (bez Kaggle i gotowych zbiorów).
Kod pobierania: `src/pobieranie.py` (wersja skryptowa) i `notebooks/01_pozyskanie_danych.ipynb` (zapis pierwotnej pracy). Czyszczenie: `src/preprocessing.py`.

## Źródła

| Źródło / URL / API | Format | Metoda pobrania | Kto odpowiada | Termin (próbka → pełne) | Status |
|---|---|---|---|---|---|
| Rejestr Cen Nieruchomości (RCN), Geoportal – usługa WFS `https://mapy.geoportal.gov.pl/wss/service/rcn`, warstwa `ms:lokale` | GML (XML) → CSV | `requests` + filtr FES (TERYT = 1465, `LOK_FUNKCJA` = mieszkalna, `DOK_DATA` 2023-01-01 – 2026-12-31), stronicowanie po 500 obiektów, sortowanie po `gid` | Mateusz Ozga | próbka 300 rekordów → pełne 18.11.2026 | ✅ 89 738 rekordów, 180 stron GML |
| Granice 18 dzielnic Warszawy – usługa ArcGIS REST | GeoJSON | `requests` + `geopandas`, złączenie przestrzenne (spatial join) | Mateusz Ozga | 18.11.2026 | ✅ 100% mieszkań z przypisaną dzielnicą |
| OpenStreetMap – Overpass API | GeoPackage (.gpkg) | `osmnx`, obszar podzielony na siatkę 3×3, zapis kafelków, ponawianie przy błędach 502 | Mateusz Ozga | 18.11.2026 | ✅ sklepy, parki, szkoły, przystanki, stacje metra |
| GUS – Bank Danych Lokalnych | JSON (API) | – | – | – | ❌ **nie użyte** – planowane w README, ale dzielnicowe dane BDL nie były potrzebne do obecnego pytania badawczego. Do decyzji zespołu, czy wracamy do tego źródła. |

Licencje: dane RCN udostępniane przez GUGiK (od 2024 r. jako dane otwarte); OSM – ODbL (wymagane podanie źródła „© OpenStreetMap contributors”).
Scraping stron (np. Otodom) nie był używany – korzystamy wyłącznie z oficjalnych API.

## Pliki w repozytorium

| Plik | Opis | Rekordy × kolumny | Jak powstaje |
|---|---|---|---|
| `data/raw/warszawa_mieszkania_full.csv` | Surowe transakcje RCN + współrzędne, dzielnica i cechy otoczenia OSM. **Nie modyfikujemy go.** | 89 738 × 45 (≈ 46 MB) | `notebooks/01_pozyskanie_danych.ipynb` |
| `data/processed/warszawa_mieszkania_clean.csv` | Zbiór oczyszczony, gotowy do EDA i modelowania. | 87 191 × 47 (≈ 51 MB), **poza gitem** | `python src/preprocessing.py` |
| `reports/wyniki_modeli.csv` | Metryki modeli na zbiorze testowym 2025. | 10 wierszy | `python src/modeling.py` |
| `reports/eksperymenty_mlflow.csv` | Zestawienie przebiegów MLflow (walidacja i test). | 10 wierszy | `python src/eksperymenty.py` |

Strony GML, kafelki GPKG i pośrednie CSV z notebooka 01 nie są wersjonowane (`.gitignore`) – są duże i odtwarzalne.
Opis kolumn: `docs/slownik_zmiennych.md`. Problemy jakościowe: `docs/jakosc_danych.md`.

## Liczba rekordów według roku (zbiór oczyszczony)

| Rok | 2023 | 2024 | 2025 | 2026* |
|---|---|---|---|---|
| Transakcje | 22 876 | 23 745 | 31 142 | 9 428 |

\* rok niepełny – ostatnia data dokumentu w danych: 2026-08-04.

## Ograniczenia danych

- `DOK_DATA` to data aktu notarialnego w RCN – nie musi być datą umowy przedwstępnej (istotne dla rynku pierwotnego).
- Cechy OSM opisują stan bazy w momencie pobrania (11.2026), a transakcje dotyczą lat 2023–2026.
- Odległości liczone są w linii prostej (EPSG:2180), nie jako droga piesza.

## Zapisany zbiór a nowe pobranie

RCN i OSM to rejestry żywe. 12.12.2026 usługa WFS zwracała już 92 635 rekordów dla tego samego filtra (w naszym zbiorze
z 18.11.2026 jest 89 738). Dlatego plik surowy zostaje w repozytorium: ponowne pobranie nie odtworzyłoby tych samych danych.
Zbiór oczyszczony można odtworzyć jedną komendą, więc od 12.12.2026 nie jest wersjonowany.

Sprawdzenie `src/pobieranie.py` (12.12.2026): strona 500 rekordów pobrana z WFS zgadza się z zapisanym zbiorem w 100%
(cena, powierzchnia, współrzędne, odległość od centrum, dzielnica). Odległość od metra policzona z 38 stacji OSM jest
identyczna z zapisaną (próba 4 000 lokali). Pełnego pobrania obiektów OSM nie powtórzono – publiczny serwer
Overpass zablokował zapytania.
