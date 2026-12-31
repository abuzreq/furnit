# Should taste differ by furniture type?

**Result: it narrowly fails the rule, so the shop keeps one shared taste for now.** Letting a like count fully for its own type and 60% for others gains 8.4 points for shoppers whose taste differs by type. For shoppers with one material taste it loses 1.03 points, and the rule allowed 1. Nothing was changed or rerun after seeing this.

**Rule, written before any result on the test half (2026-12-30):**

* **Today:** one shared taste for every type. **Candidate:** cleaner features, a like that counts fully for its own type and partly for the others, or both. One candidate and its settings are chosen on the tuning half.
* **Main measure:** share of the top 24 that fits after 32 answers, with at most 8 pieces of one type, as the Shop spreads types too.
* **The candidate replaces today's model only if,** on the test half:
  1. for shoppers whose taste differs by type, it gains at least 3 points and the 95% interval is above 0, and
  2. for shoppers with one taste across all types (style tastes, and material tastes), it loses no more than 1 point on average in either group.
* Also reported, but not part of the rule: shoppers with one taste and a single exception, results after 16 and 64 answers, and types the shopper has not answered about yet.

## Results after 32 answers, test half, 300 shoppers per row

| Shoppers | Today | Candidate | Difference, points | In the rule |
|---|---|---|---|---|
| Styles, one taste | 54% | 54% | +0.1 (-0.6 to +0.8) | at least -1: yes |
| Materials, one taste | 72% | 71% | -1.0 (-1.8 to -0.2) | at least -1: no, -1.03 |
| Colours, by type | 44% | 53% | +8.4 (+7.3 to +9.4) | at least +3: yes |
| Colours, one exception | 55% | 57% | +2.1 (+1.0 to +3.1) | not counted |

Brackets hold the 95% interval.

## Difference from today, by number of answers

| Shoppers | 16 | 32 | 64 |
|---|---|---|---|
| Styles, one taste | -0.3 (-1.1 to +0.5) | +0.1 (-0.6 to +0.8) | -0.0 (-0.7 to +0.6) |
| Materials, one taste | -1.1 (-1.9 to -0.2) | -1.0 (-1.8 to -0.2) | +0.0 (-0.8 to +0.8) |
| Colours, by type | +6.2 (+5.2 to +7.2) | +8.4 (+7.3 to +9.4) | +10.9 (+9.8 to +12.0) |
| Colours, one exception | +1.0 (-0.0 to +2.1) | +2.1 (+1.0 to +3.1) | +3.8 (+2.7 to +4.8) |

## Cleaner features do not help

Giving every type the same average **and** the same spread cuts same-type neighbours from 84% to 55% of the ten nearest (chance: 20%). It still made recommendations worse:

| Shoppers, 32 answers | Cleaner features only | With the type part |
|---|---|---|
| Styles, one taste | -0.1 (-1.1 to +0.8) | +0.6 (-0.3 to +1.4) |
| Materials, one taste | -4.0 (-5.2 to -2.9) | -0.5 (-1.5 to +0.5) |
| Colours, by type | -6.1 (-7.1 to -5.1) | +6.1 (+5.1 to +7.1) |
| Colours, one exception | -2.9 (-4.0 to -1.8) | +2.3 (+1.3 to +3.4) |

The type left in today's features seems to help: it already lets the model keep chairs and tables partly apart.

## Read with care

* "By type" shoppers draw a separate pair of colours for every type. That is extreme. Real people are probably closer to "one exception", where the gain is about 2 points.
* Nobody knows yet how often real designers differ by type. That decides whether the trade is worth it.
* The answers here are likes and dislikes on single pieces, not the three-screen exercise.
* Settings were chosen on the tuning half: 20 combinations, 300 shoppers each.
* The type part changes nothing for types the shopper has not answered about yet.

To switch it on: set `SHARED = 0.6` in `server/settings.py`.

Rerun: `python -m evaluation.features`, then `python -m evaluation.type_taste tune` and `test`.
