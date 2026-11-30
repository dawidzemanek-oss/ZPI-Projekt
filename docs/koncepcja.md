# Koncepcja projektu

**Zespół S.P.O.R.T.** · Zespołowy Projekt Analityczny 2026/27 · domena: rynek nieruchomości

## Problem i klient

Klient (osoba wyceniająca mieszkania / inwestor indywidualny) chce wiedzieć, **na ile sama lokalizacja
i otoczenie mieszkania** (bliskość metra, centrum, sklepów, parków, szkół, przystanków) wpływają na cenę
transakcyjną w Warszawie – ponad to, co wynika z metrażu, liczby izb, piętra, dzielnicy i rodzaju rynku.
Odpowiedź ma pomóc w trafniejszej wycenie i w decyzji, za które cechy otoczenia warto dopłacić.

## Główne pytanie badawcze

> Czy uwzględnienie danych o dokładnej lokalizacji i infrastrukturze otoczenia mieszkania (OpenStreetMap)
> poprawia dokładność przewidywania ceny transakcyjnej mieszkań w Warszawie w porównaniu z modelem
> opartym wyłącznie na parametrach lokalu, dzielnicy i rodzaju rynku?

## Hipotezy

| # | Hipoteza | Jak weryfikujemy | Status (30.11.2026) |
|---|---|---|---|
| H1 | Dodanie cech lokalizacji i otoczenia obniża błąd predykcji ceny (MAE) na danych testowych. | Porównanie wariantu *podstawowego* i *rozszerzonego* dla tych samych algorytmów, test na roku 2025 (`src/modeling.py`). | **Potwierdzona dla modeli drzewiastych**: MAE −12,9% (Random Forest), −10,8% (Gradient boosting). Dla Ridge brak poprawy (−0,1%) – zależności są nieliniowe. |
| H2 | Cena za m² maleje wraz z odległością od stacji metra i od centrum. | Korelacje Spearmana, mediany w strefach odległości od metra (notebook 02, sekcja 3.4). | **Potwierdzona**: r_s = −0,46 (metro), −0,49 (centrum); mediana 17 784 zł/m² do 500 m od metra vs 12 651 zł/m² powyżej 4 km. |
| H3 | Ceny za m² na rynku pierwotnym i wtórnym istotnie się różnią, a różnica zależy od dzielnicy. | Porównanie median i rozkładów, różnice median w dzielnicach (notebook 02, sekcja 3.3). | **Potwierdzona opisowo**: mediana 14 125 zł/m² (pierwotny) vs 15 689 zł/m² (wtórny); różnica wynika m.in. z lokalizacji inwestycji deweloperskich na obrzeżach. Test statystyczny – do wykonania. |

## Kryterium sukcesu

Projekt uznajemy za udany, jeśli:
1. model rozszerzony jest wyraźnie lepszy od baseline'u (stała prognoza = mediana ceny z treningu), oraz
2. dla tego samego algorytmu wariant rozszerzony ma niższe MAE niż podstawowy na **niezależnym okresie testowym** (rok 2025),
3. a wynik potrafimy przełożyć na zrozumiałą dla klienta rekomendację (które cechy otoczenia i jak mocno wpływają na cenę – SHAP, Spotkanie 7).

> Uwaga dla rzetelności: kryterium zostało spisane w tym pliku 30.11.2026, po uzyskaniu pierwszych wyników
> modeli. Schemat walidacji (podział czasowy 2023–2024 / 2025) i metryki ustalono wcześniej, w notebooku
> modelowania (25.11.2026).

## Historia zmian koncepcji

| Data | Zmiana | Uzasadnienie |
|---|---|---|
| 10.11.2026 | Wstępne tematy: przewaga własnego boiska w piłce nożnej, ścieżki rowerowe a liczba przejazdów. | Pierwsze pomysły ze Spotkania 1. |
| ok. 17.11.2026 | **Zmiana tematu** na predykcję cen mieszkań (wstępnie Kraków). | Temat piłkarski opierał się na gotowych zbiorach (football-data / Kaggle), wyłączonych w zasadach przedmiotu; dane rowerowe trudno porównywać między miastami. |
| 18.11.2026 | **Kraków → Warszawa.** | Zapytanie WFS RCN z TERYT Krakowa (1261) zwracało 0 rekordów; dla Warszawy (1465) dostępnych jest 89 738 transakcji mieszkaniowych 2023–2026. |
| 20.11.2026 | Po EDA: cel predykcji = cena lokalu (`cena_lokalu`, z `LOK_CENA_BRUTTO`), nie cena całego aktu. | `TRAN_CENA_BRUTTO` w aktach wielolokalowych obejmuje garaże/komórki i inne lokale. |
| 25.11.2026 | Pominięcie roku 2026 w modelowaniu; podział czasowy zamiast losowego. | Rok 2026 jest niepełny (dane do 08.2026); losowy podział dawałby przeciek informacji w czasie. |
| 30.11.2026 | Korekta pipeline'u czyszczenia (deduplikacja po `gid`): zbiór 29 792 → 87 191 transakcji. | Zdublowane wiersze w kopii pliku z Colaba powodowały błędne odrzucenie transakcji jednolokalowych (szczegóły: `docs/jakosc_danych.md`). Wniosek z H1 się utrzymał. |

## Dalszy plan (druga połowa projektu)

- Wariant pośredni cech (podstawowe + same współrzędne), żeby oddzielić efekt **lokalizacji** od efektu **infrastruktury**.
- Tracking eksperymentów w MLflow (Spotkanie 6), strojenie hiperparametrów, walidacja walk-forward.
- Interpretacja: SHAP dla najlepszego modelu, mapy błędów wg dzielnic (Spotkanie 7).
- Rekomendacja dla klienta i raport końcowy (Spotkanie 8).
