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

| # | Hipoteza | Jak weryfikujemy | Status (12.12.2026) |
|---|---|---|---|
| H1 | Dodanie cech lokalizacji i otoczenia obniża błąd predykcji ceny (MAE) na danych testowych. | Porównanie wariantów *podstawowego*, *pośredniego* i *rozszerzonego* dla tych samych algorytmów, test na roku 2025 (`src/modeling.py`). | **Potwierdzona dla modeli drzewiastych**: błąd niższy o 12,8% (Random Forest) i 11,3% (Gradient boosting). Zysk daje **położenie** (12,5% i 11,0%); infrastruktura dodaje 0,3–0,4%. Dla Ridge brak poprawy – zależności są nieliniowe. |
| H2 | Cena za m² maleje wraz z odległością od stacji metra i od centrum. | Korelacje Spearmana, mediany w strefach odległości od metra (notebook 02, sekcja 3.4). | **Potwierdzona**: r_s = −0,46 (metro), −0,49 (centrum); mediana 17 784 zł/m² do 500 m od metra vs 12 651 zł/m² powyżej 4 km. |
| H3 | Ceny za m² na rynku pierwotnym i wtórnym istotnie się różnią, a różnica zależy od dzielnicy. | Porównanie median i rozkładów, różnice median w dzielnicach (notebook 02, sekcja 3.3). | **Potwierdzona**: mediana 14 125 zł/m² (pierwotny) vs 15 689 zł/m² (wtórny); różnica wynika m.in. z lokalizacji inwestycji deweloperskich na obrzeżach. Test Manna–Whitneya w dzielnicach (korekta Holma): różnica istotna w 16 z 18, kierunek zależy od dzielnicy – od −3,4 tys. zł/m² (Wawer) do +5,9 tys. zł/m² (Śródmieście) dla rynku pierwotnego. |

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
| 12.12.2026 | Trzeci wariant cech (*pośredni*) oraz poprawka liczby izb. Doprecyzowanie wniosku z H1. | Uwaga z peer review Zespołu 3: porównanie dwóch wariantów nie rozdzielało efektu położenia i infrastruktury (`docs/eksperymenty.md`). |

## Dalszy plan (druga połowa projektu)

- ✅ 12.12: wariant pośredni, tracking w MLflow, walidacja walk-forward na kwartałach 2024 r., SHAP i błędy wg dzielnic.
- Korekta trendu cen w czasie i strojenie hiperparametrów; stabilność wyników na kwartałach 2025 r. (Spotkanie 7).
- Rekomendacja dla klienta i raport końcowy (Spotkanie 8).
