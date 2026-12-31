# Moat Watch engine

The source of truth for how the daily stock screen works. Any Claude session that changes the
screen, the website, the dashboard or the daily email reads this file first and keeps all of them
consistent.

## Who controls what

- **Control panel:** the owner's "control panel" chat in Claude. Changes asked for there go to every
  output at once: the website (this repo), the Claude dashboard artifacts, and the daily scheduled task.
- **Daily engine:** the scheduled task "Daily tech stock scores" (about 8:36am Sydney). It gathers
  data, scores, records the forecast, runs the feedback loop, updates the dashboard and this repo,
  and sends the email.
- **Email:** keep its format as it is. Change it only when the owner asks.
- **Website (`index.html`):** the creative canvas. The engine may improve its visuals and metrics
  (see "Weekly website improvement"), as long as it stays simple and honest.

## The parts

| File | What it is |
| --- | --- |
| `scripts/score.py` | Inputs (prices, targets, judgments) and the scoring. Weights come from `model/weights.json`. |
| `model/weights.json` | The live model: factor weights per list, trend points, analyst-upside shrink. Edited only by `learn.py`. |
| `model/baseline.json` | Frozen v1 model. Never changed, so we can always see whether learning helped. |
| `model/changelog.json` | Every model change and review, with the reason, plus any candidate on trial. |
| `scripts/record.py` | Saves the day's forecast (each stock's factors, scores and price) and SPY/QQQ prices. |
| `scripts/learn.py` | The feedback loop: compares past forecasts with actual prices and writes `data/learning.json`. |
| `data/history.json` | Daily ranks, scores and prices. Days are only ever added. |
| `data/forecasts.json` | Daily factor-level forecasts (from 2026-12-23). Days are only ever added. |
| `data/bench.json` | Daily SPY and QQQ closes, to judge picks against the index. |
| `data/learning.json` | The report card the website shows. |

## Daily steps (in the repo, after scoring)

1. Run `scripts/score.py` from this repo (update only its input tables) with `WEIGHTS=model/weights.json`.
2. `python3 scripts/record.py data/scores.json <Sydney date> --spy <SPY close> --qqq <QQQ close>`
3. `python3 scripts/learn.py`, adding `--review` on the first run of each month.
4. Commit the data, `scripts/score.py`, and anything `learn.py` changed in `model/`.

## How the engine learns (recursive self-improvement, with brakes)

- Each pick is judged against the average of all 20 over the same dates, and against QQQ.
- Each factor's rank IC (how well it ordered the next returns) is tracked at 1 week to 1 year.
- Analyst targets are calibrated: if prices move less than targets imply, upside is shrunk.
- Monthly review: once 20 days have a 1-month result, small weight steps (max 0.03, weights 0.05–0.5,
  moat floors 0.2 / 0.25 / 0.3 for the 1-, 5- and 10-year lists) make a **candidate**.
- The candidate runs in the shadow for 30+ days and is promoted only if its top 5 beat the live
  model's by at least 0.5 points a month on days it had not seen. Otherwise it is dropped.
- Judgment scores (moat, survivor, safety, role) change only on real structural news, never to fit
  past prices.

## Weekly website improvement (Sundays)

Make one improvement to `index.html` that helps the owner decide better, simply: a clearer visual,
a new honest metric, a better explanation. Rules: never remove a section or any data; keep the
"not financial advice" line and the Anthropic disclosure; test that the page loads with no script
errors at desktop and phone widths before pushing; describe the change in the daily chat message.
Do not change the email for this.

## Neocloud watch list (owner request, 24 Dec 2026)
In the email, the website and the dashboard, the Neocloud watch list (CoreWeave plus the watch stocks such as IREN) shows the same signals as the main lists:
- a green ▲N or red ▼N next to each rank for places moved since the previous day,
- price change since the previous day in green (up) or red (down),
- a green or red analyst-trend dot next to the ticker (none when trend is 0).
Previous-day values come from data/watch_history.json (written by scripts/record.py) and, for CoreWeave, from data/history.json. This is the one change to the email format the owner asked for; keep the rest of the email exactly as it is.

## Vintage: the self-improving engine (owner request, 27 Dec 2026)
The engine is named **Vintage**: like wine, its value is its age. Each model version is a vintage (v1 = 23 Dec 2026).
Permanent record (never delete or rewrite past rows):
- data/history.json and data/forecasts.json are append-only. data/seal.json seals each day once with a SHA-256 fingerprint chained to the day before; scripts/ledger.py re-checks every sealed day and reports any change.
- data/ledger.csv / ledger.json: one row per day x list x stock: vintage, rank, score, price, analyst upside, and for 1 week, 1 month, 3 months, 6 months and 1 year: actual return, return vs the 20, Good/Poor, expected return and the miss.
- data/accuracy.json: per forecast day, the average miss of raw analyst-implied returns vs the engine's corrected ones, and the hit rate of picks. The aim is that the corrected miss is lower than the raw one and trends down.
- model/calibration.json: the correction b per check length, learned daily by shrinkage regression (prior b = 1 worth 200 checks), walk-forward (each forecast uses only what was known on its date).
- model/journal.json: the engine's notebook, one self-review per day (what came due, best and worst pick, correction changes, seal problems).
Daily: scripts/record.py, then scripts/ledger.py, then scripts/learn.py.
A separate scheduled task, "Vintage: self-improving engine", runs after the daily update. It heals gaps (copies any day missing from the repo out of the dashboard artifact's history), rebuilds the ledger, runs the learning, studies what went wrong or right, and writes the notebook. It may improve the maths (new diagnostics, better calibration), but only under the brakes above: never change weights.json by hand, never edit past forecasts, test changes on past data walk-forward before using them, and log every change in model/changelog.json.

## Owner changes, 27 Dec 2026
- "Your view" removed from the website (the owner keeps his own view in his head). Don't add it back.
- "How much to trust the engine" is a mountain climb that never reaches the top: trust = 95% x E x S, where E = n/(n+60) is the evidence (weighted checked picks: 1 week 0.25, 1 month 1, 3 months 2, 6 months 3, 1 year 4) and S = clamp((hit rate - 45%)/20%) is the skill. Camps at 10, 25, 45, 65 and 85%; capped below 100% on purpose. It climbs with evidence and slides back on misses. Computed from data/ledger.json on the page.

## Buffett metric (owner request, 27 Dec 2026)
model/buffett.json holds the owner's 1-5 answers per stock to five questions: understand (can I say how it makes money and what could break it), honest (leaders straight with shareholders), spend (capital spent wisely), deliver (ships what it promises), people (good people join and stay). Score = (sum - 5) / 20 * 100; unscored stocks sit at a neutral 50. It is a fixed 10% of every list (weights v2, owner decision); learn.py never changes that weight but does measure how well it predicts. Only the control-panel chat writes buffett.json, from the owner's own words; it stores numbers only, never the owner's notes, and never anything confidential. No B badge is shown (owner request, 27 Dec 2026): the metric works only inside the scores; the website shows the numbers in the Buffett column of the full breakdown.
- model/buffett.json "public" holds Claude's own answers to the same five questions from public news and filings only (owner request). They never enter the scores; learn.py measures both (factor IC "buffett" vs "buffett_public") so the engine learns whether the owner's inside view or the public view predicts better.
- Feedback on the Buffett metric (owner request): the score used is a blend, owner_share x owner + (1 - owner_share) x Claude's public answers (model/weights.json buffett_blend, starts at 1.0 = owner only; unscored stocks stay at 50). At each monthly review, once 20 days have 3-month results, learn.py compares how well each view predicted (rank IC) and moves owner_share 0.1 toward the better one (bounds 0.2 to 1.0), through the usual shadow-candidate test. Where the owner said "use your number", those answers come from Claude's public view and are marked from_claude.
- 27 Dec 2026: owner scored NVDA, ANET (questions 2-3 from Claude), AMZN and ORCL from inside experience, and asked Claude to score the rest from public evidence (source "claude-public", outlined B). ANT stays at 50: Claude is made by Anthropic. The engine compares the owner's and Claude's views only on stocks the owner scored himself. Claude's public scores should be refreshed when big news changes the picture (log the change).
- 27 Dec 2026: SpaceX (SPCX, listed 12 Jun 2026) added to the watch list in score.py's W (scored the same way, kept out of the 20). Its Buffett metric is Claude's public view.
- Buffett metric upkeep (the "Vintage: self-improving engine" task, Sundays): review Claude's public answers ("claude-public" in scores and public) against the past week's news; change a number only for material news (management change, scandal, big deal, guidance miss or beat pattern, layoffs or talent exodus), log the change and reason in model/changelog.json, and recompute the score. Never change the owner's answers (source "owner"): AMZN, ORCL, NVDA and ANET's owner answers are kept exactly as given. Owner answers enter only from the control-panel chat.
- Daily data fetch (overrides any older list in the daily task's prompt): get the same daily figures for every watch stock in score.py's W list, now IREN, SPCX (SpaceX), KO (Coca-Cola) and EQIX (Equinix), including its TREND count.
- 28 Dec 2026 (owner request): Coca-Cola (KO) and Equinix (EQIX) added to the watch list in score.py's W: scored the same way, kept out of the 20. The section is now called "Watch list" everywhere (website, dashboards, email), and all of them, the daily email included, show CoreWeave plus every stock in W. KO and EQIX have no Buffett answers yet, so they sit at the neutral 50. The owner chose not to add VOO, SMCI or NXT.

## Expected return instead of sales growth (owner request, 29 Dec 2026)
The 5-year and 10-year lists (website, picture, email tables) show the best-estimate expected share return a year (ret_5y, ret_10y from score.py, settings in model/weights.json return_model) instead of sales growth. Sales growth stays in its own chart and the details. Loss-making stocks show "–" (no estimate). Dividends are not included. record.py keeps ret_5y and ret_10y, so they enter the permanent record; the Vintage engine compares them with actual yearly returns as they mature and may tune return_model's settings (growth_haircut, fade, pe_pull) under the usual brakes, walk-forward tested and logged.

## Five-level grades for checked picks (owner request, 29 Dec 2026)
Each check (1 week, 1 month, 3 months, 6 months, 1 year) is graded by how many percentage points the pick beat (+) or trailed (-) the average of the 20 over the same dates: 🌟 Excellent (>= big), ✅ Good (>= small), ⚪ Even (between -small and +small), ❌ Poor (> -big), ⛔ Very poor (<= -big). Bands (small, big): 1 week (0.5, 2), 1 month (1, 4), 3 months (2, 8), 6 months (3, 12), 1 year (5, 15). ledger.py writes them as <check>_grade; website ledger and the email's "Were our picks good?" table show them. The Good/Poor counts and hit rates stay simple (beat the 20 or not).

## Your 80-20 (owner request, 29 Dec 2026)
Top of the website and near the top of the email. Accumulated score = average of each report day's three list scores over the last 30 days (rolling, so it is fresh and ready whatever the payday). Steady core (80%): survivor >= 75 and safety >= 70 today; top 3, so the 80% can be spread. Growth slice (20%): everyone else with survivor >= 40; top 2. Warnings when picks share a big risk (two or more Taiwan-dependent, or both growth picks AI builders). scripts/eighty20.py writes data/eighty20.json daily (run after ledger.py); the website computes the same rules from history. Owner's design, with Claude's three changes he approved: rolling 30 days, growth = best accumulated among less-safe with a survival floor (not the lowest safety), and spread the 80% across 2-3 names.

## Private watch stocks (owner request, 31 Dec 2026)
This repository and website are public. The owner may follow extra stocks privately; they are named only in the private scheduled tasks and private dashboards, never here. score.py scores them from the file named in the PRIVATE_WATCH environment variable and writes them only to watch_private.json, which must never be committed. Before copying any dashboard file into this repo, drop every watch row whose ticker is not in score.py's W. Never add a private stock to W, the data files, notes, the journal or commit messages.
- 1 Jan 2027 (owner request): Dell (DELL) added to the watch list in W. Owner's rule for new names: worth monitoring goes to the watch list; it joins the 20 only if its moat earns it a place. Dell's moat is narrow (40), so it stays on the watch list. Its Buffett metric is Claude's public view (80).
