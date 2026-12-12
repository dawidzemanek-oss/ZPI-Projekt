# Eksperymenty

Tracker: **MLflow** (lokalnie, bez konta i bez wysyłania danych na zewnątrz). Kod: `src/eksperymenty.py`, pełne zestawienie
przebiegów: `reports/eksperymenty_mlflow.csv` (kolumna `run_id` odpowiada przebiegowi w MLflow).

**Wspólne warunki:** ten sam zbiór (`src/preprocessing.py`), te same modele i hiperparametry (`random_state=42`), trening
2023–2024 (46 621 transakcji), test 2025 (31 142). W każdym porównaniu zmienia się tylko zestaw cech.

**Punkt odniesienia:** baseline (mediana ceny z treningu) ma na teście MAE 308 762 zł.

**Kryterium decyzji:** średnie MAE z walidacji walk-forward na trzech kwartałach 2024 r. (trening na wszystkim przed danym
kwartałem). Rok 2025 służy tylko do potwierdzenia. Hipotezy i progi zapisano w kodzie w osobnym commicie
przed uruchomieniem eksperymentów.

## EXP-1: poprawka liczby izb

**Hipoteza.** Zamiana niewiarygodnej liczby izb (0 lub mniej niż 8 m² na izbę; 1 814 rekordów) na brak danych obniży MAE
o co najmniej 0,5%. Przy mniejszym zysku poprawkę zachowujemy, o ile MAE nie wzrośnie o więcej niż 0,5%.

| Model (cechy rozszerzone) | Wariant | Walidacja MAE (śr. ± odch.) | Test 2025 MAE |
|---|---|---:|---:|
| Random Forest | A: izby surowe | 130 227 ± 2 814 | 126 021 |
| Random Forest | B: izby poprawione | 130 927 ± 2 726 | 125 941 |
| Gradient boosting | A: izby surowe | 127 286 ± 3 897 | 126 428 |
| Gradient boosting | B: izby poprawione | **126 604 ± 3 447** | **125 135** |

**Wniosek.** Wynik jest mieszany. Dla Gradient boosting hipoteza potwierdzona (walidacja +0,54%, test +1,02%).
Dla Random Forest odrzucona: błąd na walidacji wzrósł o 0,54%, czyli minimalnie ponad przyjętą tolerancję, a na teście
spadł o 0,06%. Wszystkie te różnice są mniejsze niż rozrzut między kwartałami (ok. 3 tys. zł), więc nie świadczą o realnej
zmianie jakości modelu.
**Decyzja:** zachowujemy poprawkę, bo usuwa błędne dane, a najlepszym modelem na walidacji jest Gradient boosting.
Dla Random Forest to odstępstwo od reguły przyjętej przed eksperymentem.

## EXP-2: położenie a infrastruktura

**Hipoteza.** (a) Samo położenie (współrzędne, odległość od centrum) obniży MAE o co najmniej 5% względem cech podstawowych.
(b) Infrastruktura z OSM (metro, sklepy, parki, szkoły, przystanki) obniży je o co najmniej kolejne 2%.

| Model | Wariant | Walidacja MAE (śr. ± odch.) | Test 2025 MAE |
|---|---|---:|---:|
| Random Forest | A: podstawowy | 150 828 ± 3 858 | 144 507 |
| Random Forest | B: + położenie | **129 089 ± 2 072** | 126 509 |
| Random Forest | C: + infrastruktura | 130 927 ± 2 726 | 125 941 |
| Gradient boosting | A: podstawowy | 148 134 ± 866 | 141 079 |
| Gradient boosting | B: + położenie | 129 664 ± 3 289 | 125 574 |
| Gradient boosting | C: + infrastruktura | **126 604 ± 3 447** | **125 135** |

| Porównanie | Model | Walidacja | Test 2025 | Próg | Wynik |
|---|---|---:|---:|---:|---|
| A → B (położenie) | Random Forest | +14,4% | +12,5% | 5% | potwierdzona |
| A → B (położenie) | Gradient boosting | +12,5% | +11,0% | 5% | potwierdzona |
| B → C (infrastruktura) | Random Forest | −1,4% | +0,4% | 2% | odrzucona |
| B → C (infrastruktura) | Gradient boosting | +2,4% | +0,3% | 2% | potwierdzona na walidacji, **niepotwierdzona na teście** |

(Wartość dodatnia oznacza spadek MAE).

**Wniosek.** Położenie wyraźnie poprawia wycenę w obu modelach. Dla infrastruktury nie mamy wiarygodnego dowodu, że poprawia
prognozę ponad samo położenie. Nie oznacza to, że metro czy sklepy nie mają znaczenia dla cen – współrzędne pozwalają modelowi
odtworzyć większość tej informacji.
**Decyzja:** model roboczy to Gradient boosting w wariancie rozszerzonym (najniższe MAE na walidacji). W raporcie końcowym
zysk przypisujemy położeniu, nie infrastrukturze.

## Interpretacja modelu roboczego (SHAP)

`src/interpretacja.py`, próba 3 000 transakcji z 2025 r., wyniki w `reports/interpretacja/`.

![Wpływ cech na wycenę](../reports/interpretacja/shap_waznosc.svg)

- Najsilniej działają: powierzchnia (średnio 251 tys. zł), data transakcji (73), odległość od centrum (67),
  odległość od metra (53) i rodzaj rynku (45 tys. zł).
- Odległość od metra ma wysoki SHAP, choć jej dodanie prawie nie poprawia prognozy (EXP-2). Te wyniki się nie wykluczają:
  cechy są ze sobą powiązane i model rozdziela między nie ten sam efekt położenia. SHAP opisuje działanie modelu,
  a nie wpływ przyczynowy na cenę.
- Błąd względny (MAE do mediany ceny) jest najwyższy w Śródmieściu (25%) i na Ochocie (21%), najniższy m.in. na
  Białołęce i Targówku (13%).
- W 16 z 18 dzielnic model średnio zaniża ceny z 2025 r. (wyjątki: Bemowo, Ursynów) – drzewa nie ekstrapolują trendu
  cen poza okres treningowy.

## Jak powtórzyć

```bash
python src/preprocessing.py
python src/eksperymenty.py
python src/interpretacja.py
mlflow ui --backend-store-uri sqlite:///mlflow.db
```
