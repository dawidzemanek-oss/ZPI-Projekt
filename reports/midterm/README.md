# Raport midterm – S.P.O.R.T.

- Gotowy raport: `MT_raport_S.P.O.R.T.pdf`
- Źródło: `MT_raport_S.P.O.R.T.qmd` (Quarto). Wykresy w `figures/` (wektorowe SVG i PDF, mapa jako PNG)
  generuje `wykresy.py` z danych w repozytorium.

## Jak wygenerować PDF

Wymagane tylko [Quarto](https://quarto.org/docs/get-started/) – PDF powstaje przez wbudowany w nie Typst,
instalacja LaTeX-a nie jest potrzebna.

```bash
# z katalogu głównego repozytorium
python src/preprocessing.py
python src/modeling.py
python reports/midterm/wykresy.py
quarto render reports/midterm/MT_raport_S.P.O.R.T.qmd
```

Tabela wyników w raporcie jest przepisana z `reports/wyniki_modeli.csv` – po zmianie modeli trzeba ją zaktualizować.
