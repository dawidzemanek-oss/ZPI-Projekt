# Raport midterm – S.P.O.R.T.

Źródło raportu: `MT_raport_S.P.O.R.T.qmd` (Quarto). Wykresy (SVG + PDF, wektorowe) w `figures/`
generuje `wykresy.py` z danych w repozytorium.

## Jak wygenerować PDF

Wymagane: [Quarto](https://quarto.org/docs/get-started/) i TinyTeX (`quarto install tinytex`).

```bash
# z katalogu głównego repozytorium
python src/preprocessing.py
python src/modeling.py
python reports/midterm/wykresy.py
quarto render reports/midterm/MT_raport_S.P.O.R.T.qmd --to pdf
```

Wynik: `reports/midterm/MT_raport_S.P.O.R.T.pdf`. Do Classroom plik zgodnie z poleceniem:
`MT_raport_S.P.O.R.T..pdf` (wzorzec `MT_raport_[nazwa_zespolu].pdf`).

**Przed złożeniem:** uzupełnić sekcję 7 (podział pracy – kto napisał które sekcje).
