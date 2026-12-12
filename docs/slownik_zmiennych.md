# Słownik zmiennych

Zbiór: `data/processed/warszawa_mieszkania_clean.csv` (87 191 × 47, tworzony przez `src/preprocessing.py`). Kolumny z prefiksami `TRAN_`, `DOK_`,
`NIER_`, `LOK_` pochodzą wprost z RCN (schemat warstwy `ms:lokale`). Pozostałe zostały wyliczone przez zespół.

**W modelu** – ✅ cecha wejściowa w `src/modeling.py`, 🎯 zmienna celu.

## Zmienne źródłowe RCN

| Nazwa kolumny | Typ | Opis | Wartości / jednostka | Źródło | W modelu |
|---|---|---|---|---|---|
| `gid` | int64 | Identyfikator rekordu w usłudze WFS | unikalny | RCN WFS | |
| `TRAN_LOKALNY_ID_IIP` | object | Identyfikator transakcji w RCN | UUID | RCN WFS | |
| `TRAN_WERSJA_ID` | object | Wersja rekordu transakcji | znacznik czasu ISO | RCN WFS | |
| `TRAN_OZNACZENIE_TRANS` | int64 | Numer transakcji | – | RCN WFS | |
| `TRAN_RODZAJ_TRANS` | object | Tryb transakcji | po czyszczeniu tylko `wolnyRynek` | RCN WFS | |
| `TRAN_RODZAJ_RYNKU` | object | Rodzaj rynku | `rynekPierwotny`, `rynekWtorny` | RCN WFS | |
| `TRAN_SPRZEDAJACY` | object | Typ sprzedającego | osobaFizyczna, osobaPrawna, JST, skarbPanstwa | RCN WFS | |
| `TRAN_KUPUJACY` | object | Typ kupującego | osobaFizyczna, osobaPrawna, skarbPanstwa | RCN WFS | |
| `TRAN_CENA_BRUTTO` | float64 | Cena całego aktu (może obejmować kilka lokali, garaż) | PLN | RCN WFS | ❌ (przeciek celu) |
| `TRAN_VAT` | float64 | VAT transakcji | PLN, 91% braków | RCN WFS | ❌ |
| `DOK_OZNACZENIE` | object | Numer aktu notarialnego (repertorium) | np. `264/2023` | RCN WFS | |
| `DOK_DATA` | date | Data aktu notarialnego | YYYY-MM-DD, 2023-01-02 – 2026-08-04 | RCN WFS | (przez `czas`) |
| `DOK_TWORCA` | object | Notariusz sporządzający akt | – | RCN WFS | |
| `NIER_PRAWO` | object | Rodzaj prawa | po czyszczeniu tylko własność lokalu | RCN WFS | |
| `NIER_UDZIAL` | object | Udział w prawie | po czyszczeniu tylko `1/1` | RCN WFS | |
| `NIER_CENA_BRUTTO` | float64 | Cena nieruchomości | PLN | RCN WFS | ❌ (przeciek celu) |
| `NIER_VAT` | float64 | VAT nieruchomości | PLN, 89% braków | RCN WFS | ❌ |
| `LOK_ID_LOKALU` | object | Identyfikator lokalu w ewidencji | – | RCN WFS | |
| `LOK_LICZBA_IZB` | int64 | Liczba izb – wartość źródłowa, bez poprawek | 0–116 (zob. `jakosc_danych.md`) | RCN WFS | (przez `liczba_izb`) |
| `LOK_NR_KOND` | float64 | Numer kondygnacji | −1 – 46, 0,6% braków | RCN WFS | ✅ |
| `LOK_POW_UZYT` | float64 | Powierzchnia użytkowa | m², 12,4–344 | RCN WFS | ✅ |
| `LOK_POW_PRZYN` | float64 | Powierzchnia pomieszczeń przynależnych | m², 78% braków | RCN WFS | |
| `LOK_CENA_BRUTTO` | float64 | Cena lokalu (podstawa `cena_lokalu`) | PLN | RCN WFS | ❌ (przeciek celu) |
| `LOK_VAT` | float64 | VAT lokalu | PLN, 89% braków | RCN WFS | ❌ |
| `LOK_ADRES` | object | Adres lokalu | `MSC:…;UL:…;NR_PORZ:…` | RCN WFS | |

## Zmienne wyliczone przez zespół

| Nazwa kolumny | Typ | Opis | Wartości / jednostka | Źródło | Uzasadnienie / hipoteza | W modelu |
|---|---|---|---|---|---|---|
| `northing_2180`, `easting_2180` | float64 | Współrzędne punktu lokalu w układzie PL-1992 | m | geometria GML RCN | Układ metryczny do liczenia odległości | |
| `latitude`, `longitude` | float64 | Współrzędne geograficzne (przeliczone `pyproj`) | ° (EPSG:4326), 52,10–52,36 / 20,86–21,25 | GML → pyproj | Dokładna lokalizacja ponad dzielnicę (H1) | ✅ |
| `district` | object | Dzielnica Warszawy | 18 wartości | ArcGIS REST, spatial join | Główny czynnik lokalizacyjny w wariancie podstawowym | ✅ (one-hot) |
| `distance_center_km` | float64 | Odległość w linii prostej od Pałacu Kultury i Nauki | km, 0,26–17,8 | wyliczone | Cena maleje z odległością od centrum (H2) | ✅ |
| `distance_metro_m` | float64 | Odległość do najbliższej stacji metra | m, 29–14 631 | OSM | Dostęp do metra podnosi cenę (H2) | ✅ |
| `shops_500m` | int64 | Liczba sklepów w promieniu 500 m | szt., 0–510 | OSM (`shop=*`) | Dostępność usług w okolicy | ✅ |
| `parks_1000m` | int64 | Liczba parków w promieniu 1 km | szt., 0–30 | OSM (`leisure=park`) | Zieleń jako czynnik cenotwórczy | ✅ |
| `schools_1000m` | int64 | Liczba szkół w promieniu 1 km | szt., 0–51 | OSM (`amenity=school`) | Ważne dla rodzin | ✅ |
| `bus_stops_500m` | int64 | Liczba przystanków autobusowych w promieniu 500 m | szt., 0–40 | OSM (`highway=bus_stop`) | Dostępność komunikacji naziemnej | ✅ |
| `akt_id` | object | Klucz aktu: `DOK_OZNACZENIE` + `DOK_DATA` + `DOK_TWORCA` | tekst | wyliczone | Identyfikacja aktów wielolokalowych | |
| `lokali_w_akcie` | int64 | Liczba lokali w tym samym akcie | 1–16 | wyliczone | Wykrywanie pakietów (czyszczenie, krok 3) | |
| `cena_lokalu` | float64 | Cena samego lokalu: `LOK_CENA_BRUTTO`, dla aktów jednolokalowych uzupełniona z `NIER_`/`TRAN_CENA_BRUTTO` | PLN, 89 142 – 10 458 000 | wyliczone | Cena całego aktu zawyża wartość lokalu | 🎯 cel |
| `cena_m2` | float64 | `cena_lokalu / LOK_POW_UZYT` | PLN/m², 4 016 – 44 989 | wyliczone | Porównywalna miara ceny w EDA | ❌ (przeciek celu) |
| `liczba_izb` | float64 | Liczba izb po poprawce: 0 izb lub mniej niż 8 m² na izbę → brak | 1–14, 2,1% braków | z `LOK_LICZBA_IZB` i `LOK_POW_UZYT` | Układ mieszkania ponad metraż; usunięcie błędnych wpisów | ✅ |
| `rok`, `kwartal`, `miesiac` | int64 / object | Rok, kwartał (`2023Q1`), miesiąc (`2023-01`) z `DOK_DATA` | – | wyliczone | Trendy w EDA, podział trening/test | |
| `czas` | int | Data aktu jako liczba dni (ordinal) – tworzona w `src/modeling.py` | dni | wyliczone | Trend cen w czasie (wzrost 2023→2024 o 18,7% r/r) | ✅ |
| `rynek` | object | Rodzaj rynku – etykieta po polsku | `Rynek pierwotny`, `Rynek wtórny` | z `TRAN_RODZAJ_RYNKU` | Różnice cen pierwotny/wtórny (H3) | ✅ (one-hot) |
| `strefa_metro` | category | Przedział odległości od metra | `< 500 m`, `500–1000 m`, `1–2 km`, `2–4 km`, `> 4 km` | binning `distance_metro_m` | Czytelne porównanie median w EDA | |
| `kategoria_metrazu` | category | Klasa wielkości mieszkania | 5 klas (Kawalerki < 35 m² … Apartamenty > 100 m²) | binning `LOK_POW_UZYT` | Porównania w EDA | |

Zmienne oznaczone „przeciek celu” są jawnie wykluczone z modelu – zawierają cenę lub wartości z niej wyliczone.
