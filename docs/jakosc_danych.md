# Raport jakości danych

Żywy dokument – rozwiązane problemy oznaczamy **[DONE]**. Liczby „Zakres” odnoszą się do surowego zbioru
`data/raw/warszawa_mieszkania_full.csv` (89 738 rekordów), o ile nie zaznaczono inaczej.
Implementacja wszystkich działań: `src/preprocessing.py`.

## Zbiór 1: transakcje RCN (`warszawa_mieszkania_full.csv`)

| Problem | Zakres | Planowane / wykonane działanie | Kto | Status |
|---|---|---|---|---|
| Transakcje spoza wolnego rynku (przetarg, egzekucja, bonifikata, bezprzetargowa) – ceny nierynkowe | 100 rekordów (49 przetarg, 27 egzekucja, 20 bonifikata, 4 bezprzetargowa) | Usunięcie (krok 1) | Dawid Zemanek | **[DONE]** |
| Brak rodzaju rynku (pierwotny/wtórny) | 1 rekord | Usunięcie (krok 1) | Dawid Zemanek | **[DONE]** |
| Prawo inne niż własność lokalu (np. spółdzielcze) | 15 rekordów | Usunięcie (krok 1) | Dawid Zemanek | **[DONE]** |
| Sprzedaż udziałów (`NIER_UDZIAL` ≠ 1/1, np. 1/2, 1/4) – powierzchnia dotyczy całego lokalu, więc cena/m² jest zaniżona | 2 086 rekordów (≈ 2,3%) | Usunięcie (krok 2) | Dawid Zemanek | **[DONE]** |
| `TRAN_CENA_BRUTTO` w aktach wielolokalowych obejmuje kilka lokali (mieszkanie + garaż, pakiety) | akty z > 1 lokalem | Cena celu = `LOK_CENA_BRUTTO` (`cena_lokalu`); dla aktów jednolokalowych uzupełnienie z `NIER_`/`TRAN_CENA_BRUTTO` | Dawid Zemanek | **[DONE]** |
| Akty wielolokalowe bez ceny jednostkowej lub z ceną pakietu powieloną na każdy lokal | 53 + 40 rekordów | Usunięcie jako niejednoznaczne (krok 3) | Dawid Zemanek | **[DONE]** |
| Duplikaty transakcji (ten sam lokal, data i cena) | 35 rekordów | Deduplikacja (krok 4) | Dawid Zemanek | **[DONE]** |
| Nierealne ceny lokalu (< 80 000 zł) | 225 rekordów | Usunięcie (krok 5) | Dawid Zemanek | **[DONE]** |
| Powierzchnia < 12 m² lub > 350 m² | 23 rekordy | Usunięcie (krok 5) | Dawid Zemanek | **[DONE]** |
| Skrajna cena/m² (< 4 000 lub > 45 000 zł/m²) | 1 008 rekordów przed wcześniejszymi krokami, 209 usuniętych w kroku 6 | Usunięcie (krok 6) | Dawid Zemanek | **[DONE]** |
| Kolumny puste / stałe (`SERWIS_RCN`, `NIER_OPIS`, `NIER_POW_GRUNTU`, `LOK_INFO`, `TERYT`, `TRAN_PRZESTRZEN_NAZW`, `NIER_RODZAJ`, `LOK_FUNKCJA`, `warsaw_location_ok`) | 9 kolumn | Usunięcie kolumn | Dawid Zemanek | **[DONE]** |
| Znak BOM w nagłówku (`gid`) i liczby zapisane jako tekst z przecinkiem dziesiętnym | cały plik | `encoding="utf-8-sig"`, `to_numeric` z zamianą `,` → `.` | Dawid Zemanek | **[DONE]** |
| Uszkodzona kopia pliku w Colabie: sklejone wiersze (linia 2042, 55 pól zamiast 45) i przesunięte kolumny (`'True'` w miejscu współrzędnych) | kopia robocza (165 119 wierszy) | `on_bad_lines="warn"`, filtr zakresu współrzędnych; docelowo praca na pliku z repo | Dawid Zemanek | **[DONE]** |
| **Zdublowane wiersze w kopii z Colaba → błędne odrzucenie zwykłych transakcji.** Duplikaty zawyżały `lokali_w_akcie` do ≥ 2, więc transakcje jednolokalowe wyglądały jak „pakiety z powieloną ceną” i były usuwane w kroku 3. | 57 399 poprawnych transakcji wyrzuconych (zbiór 29 792 zamiast 87 191) | Deduplikacja po `gid` **przed** liczeniem lokali w akcie; test: dodanie 75 000 sztucznych duplikatów nie zmienia wyniku | Dawid Zemanek | **[DONE]** 30.11 |
| Liczba izb = 0 (prawdopodobnie brak danych zakodowany jako 0) | 1 769 rekordów w zbiorze czystym (2,0%) | Nowa kolumna `liczba_izb`: 0 → brak (NaN), imputacja medianą w pipeline modelu. Wpływ na MAE: EXP-1 w `docs/eksperymenty.md` | Dawid Zemanek | **[DONE]** 12.12 |
| Nierealna liczba izb względem metrażu (maks. 116 izb przy 55,6 m²) | 45 rekordów z < 8 m² na izbę | `liczba_izb` → brak (NaN). Próg zależy od metrażu zamiast stałego „> 10 izb”: 11 izb przy 303 m² jest możliwe (3 takie rekordy zostają), a 8 izb przy 35 m² nie | Dawid Zemanek | **[DONE]** 12.12 |
| Brak numeru kondygnacji (`LOK_NR_KOND`) | 584 surowe / 525 w czystym (0,6%) | Imputacja medianą w pipeline modelu (na zbiorze treningowym) | Maksymilian Wrześniewski | **[DONE]** |
| Kondygnacja ujemna (−1) | 8 rekordów | Pozostawiona – możliwa suterena, liczba zbyt mała, by wpłynąć na model | Dawid Zemanek | **[DONE]** 12.12 |
| `DOK_DATA` = data aktu, nie data zawarcia umowy (istotne dla rynku pierwotnego) | cały zbiór | Opisać jako ograniczenie w raporcie; brak możliwości korekty | cały zespół | Ograniczenie |

## Zbiór 2: cechy otoczenia z OpenStreetMap

| Problem | Zakres | Planowane / wykonane działanie | Kto | Status |
|---|---|---|---|---|
| Overpass API zwracał 502 Bad Gateway (przeciążenie) | pojedyncze kafelki siatki 3×3 | Zapis kafelków, pomijanie pobranych, ponawianie z opóźnieniem | Mateusz Ozga | **[DONE]** |
| Duplikaty obiektów OSM na styku kafelków | 19 (sklepy/parki), 9 (szkoły/transport) | Deduplikacja po identyfikatorze OSM | Mateusz Ozga | **[DONE]** |
| Stacje metra planowane (`railway=proposed`) traktowane jak istniejące | 23 obiekty | Wykluczenie; użyto 38 obiektów `railway=station` + `station=subway` | Mateusz Ozga | **[DONE]** |
| 38 obiektów metra – czy to czynne stacje? | cecha `distance_metro_m` | Lista nazw z OSM (12.12): 38 czynnych stacji M1 i M2, stacje w budowie (Lazurowa, Chrzanów, Karolin) nie są liczone. Stacje z datą otwarcia w OSM (37 z 38, brak daty dla Bródna) otwarto najpóźniej 28.09.2022, czyli przed pierwszą transakcją. Odległość dotyczy punktu stacji, nie wejścia | Mateusz Ozga | **[DONE]** 12.12, odległość do wejścia: ograniczenie |
| Wysoka liczba sklepów (maks. 510 w promieniu 500 m) – możliwe wielokrotne reprezentacje jednego obiektu | 1 062 rekordy z > 300 sklepami | Wizualna weryfikacja na mapie (Śródmieście); ewentualnie transformacja log | Mateusz Ozga | OTWARTE |
| Niezgodność czasowa: stan OSM z 11.2026 vs transakcje 2023–2026 | cały zbiór | Opisać jako ograniczenie | cały zespół | Ograniczenie |
| Wiele lokali w jednym punkcie (współrzędne budynku) – model może „zapamiętać” budynek | 15 344 punkty na 89 738 lokali; 43,6% transakcji testowych leży w punkcie znanym z treningu | Porównanie błędu: MAE 116 tys. zł w punktach znanych, 132 tys. zł w nowych (`src/interpretacja.py`). Zysk z położenia jest też w punktach nowych: 144,8 → 130,7 tys. zł | cały zespół | Ograniczenie |
