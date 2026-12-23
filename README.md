# Moat Watch

A daily screen of 20 tech and AI stocks for a long-term investor, plus a small neocloud watch list.
It is a screening tool, not financial advice.

- `index.html`: the page. It reads the three files in `data/`.
- `data/scores.json`: today's scores, plus the scoring code and input notes behind them.
- `data/history.json`: every day's ranks, scores and prices. Days are only ever added, never dropped.
- `data/watch.json`: the neocloud watch list (IREN, Sharon AI).
- `scripts/score.py`: the exact scoring rules. Run it in a separate folder, because it writes a one-day `history.json`.
- `scripts/snapshot.py`: draws the daily picture (needs matplotlib).

```
python3 scripts/snapshot.py data/scores.json data/history.json out.png "23 Dec 2026"
```

- `ENGINE.md`: how the whole engine works and who controls what. Read this first.
- `model/`: the live weights, the frozen v1 baseline and the learning log.
- `scripts/record.py` and `scripts/learn.py`: the daily forecast record and the feedback loop.
- `data/forecasts.json`, `data/bench.json`, `data/learning.json`: forecast memory, index prices and the report card.

Moat, survivor and safety scores are judgments and can be wrong.
ANT is Anthropic, which makes Claude, the AI that writes the daily update.
