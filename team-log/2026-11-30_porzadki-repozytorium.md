# 2026-11-30 – porządki w repozytorium i korekta czyszczenia danych

Rodzaj wpisu: podsumowanie prac (nie protokół ze spotkania zespołu). Autor: Dawid Zemanek.

## Co zostało zrobione
- Naprawiono uszkodzony notebook modelowania (błąd JSON po edycji z 25.11 – notebook nie otwierał się w Jupyterze ani na GitHubie).
- Uporządkowano strukturę repozytorium zgodnie z wymaganiami przedmiotu: `data/raw/`, `data/processed/`,
  `src/`, `docs/`, numeracja notebooków `01–03`, `.gitignore`, `requirements.txt`; usunięto puste pliki-zaślepki i stare docs o temacie piłkarskim.
- Czyszczenie i modelowanie przeniesiono do skryptów: `src/preprocessing.py`, `src/modeling.py`
  (jedna komenda, deterministyczne, `random_state=42`). Notebook 02 wywołuje funkcje ze skryptu.
- Notebooki korzystają ze ścieżek względnych zamiast Google Colab / Drive; 02 i 03 uruchomione ponownie od zera.
- Uzupełniono dokumentację: `docs/koncepcja.md`, `docs/dane.md`, `docs/jakosc_danych.md`, `docs/slownik_zmiennych.md`, README.

## Podjęte decyzje
- **Korekta błędu w czyszczeniu danych.** Kopia pliku surowego używana w Colabie (165 119 wierszy) zawierała
  zdublowane rekordy. Duplikaty sztucznie zawyżały liczbę lokali w akcie, więc 57 399 zwykłych transakcji
  jednolokalowych było odrzucanych jako „akty wielolokalowe z powieloną ceną”. Pipeline deduplikuje teraz po `gid`
  przed liczeniem lokali w akcie. Zbiór oczyszczony: **29 792 → 87 191 transakcji**
  (zgodnie z liczbą podaną we wnioskach EDA z 20.11).
- Wyniki modeli przeliczone na poprawionym zbiorze (trening 46 621, test 31 142 transakcji). Wniosek się utrzymał:
  cechy lokalizacji i otoczenia obniżają MAE o 12,9% (Random Forest) i 10,8% (Gradient boosting); najlepsze MAE 126 021 zł.

## Co blokuje / otwarte
- Raport midterm: w Classroom zadanie „Lab_05 Midterm” ma status „Nieoddane (spóźnione)” (termin 21.11) – szkic w `reports/midterm/`, trzeba go uzupełnić, wyrenderować do PDF i złożyć.
- Wpisy team logu ze spotkań 2–4 są szkicami odtworzonymi z historii repo – **każdy członek zespołu powinien uzupełnić pola TODO**.
- Otwarte problemy jakościowe (liczba izb = 0 w 1 769 rekordach, weryfikacja OSM) – `docs/jakosc_danych.md`.
- Zespół powinien zrobić `git pull` – zmieniły się nazwy notebooków i ścieżki do danych.

## Zadania do Spotkania 6 (05–06.12.2026)
| Kto | Co | Termin |
|---|---|---|
| TODO | Uzupełnić szkice team logu 2–4 | 04.12 |
| TODO | Dokończyć i złożyć raport midterm (PDF) | jak najszybciej |
| TODO | MLflow: logowanie eksperymentów z `src/modeling.py` | 06.12 |
| TODO | Problem „izby = 0” – decyzja i wpływ na MAE | 06.12 |
