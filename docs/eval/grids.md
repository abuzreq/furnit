# Choosing the exercise's pieces

**Result: the current mix stays, and picking for longer helps.** No direct version met the rule. On style tastes all of them did worse. 200 simulated shoppers per world, run once.

**Rule, written before any result on the test half (2026-12-30):**

* **Main measure:** share of the top 24 recommendations that fits either taste after three grids, for simulated shoppers with two styles, on the test half.
* **To replace the current mix,** a direct version needs at least +3 points, a 95% interval above 0, and no loss of more than 1 point on the less-served taste.
* **The shop may say "picking more improves recommendations"** only if five grids beat three in both worlds (style tastes and material tastes), with the interval above 0.

**Versions compared:**

* **mix:** the shop today. Five pieces the shopper would plausibly like, three from looks not shown yet.
* **direct 3:** the three open places go to pieces whose answers should improve the top 24 most.
* **direct 8:** all eight places are chosen that way.
* **unsure 3:** the three open places go to pieces that cut the model's uncertainty over the whole shop most.
* **random:** any eight pieces, varied by type.

## Share of the top 24 that fits, after three grids

| Version | Style tastes | Against the mix, points | Material tastes | Against the mix, points |
|---|---|---|---|---|
| mix | 58% |  | 64% |  |
| direct 3 | 54% | -4.3 (-6.6 to -1.9) | 63% | -0.3 (-2.6 to +2.0) |
| direct 8 | 53% | -5.7 (-8.1 to -3.3) | 62% | -1.3 (-3.7 to +1.2) |
| unsure 3 | 54% | -4.1 (-5.9 to -2.3) | 63% | -0.6 (-2.7 to +1.5) |
| random | 54% | -4.2 (-6.6 to -1.9) | 61% | -2.9 (-5.8 to -0.0) |

Brackets hold the 95% interval.

## Picking for longer, with the mix

| Grids | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Style tastes | 47% | 56% | 58% | 61% | 62% | 63% |
| Material tastes | 52% | 59% | 64% | 67% | 70% | 71% |

Five grids beat three by +3.7 (+2.1 to +5.2) points on styles and +6.1 (+4.3 to +7.9) on materials. Gains shrink after about five.

## Why direct picking loses here

This is a reading of the numbers, not something tested on its own.

* **It closes in too early.** Pieces that improve today's top 24 most are close to what the shopper already tapped. They get tapped more often, but other tastes stay hidden.
* **Chasing uncertainty is not the same as finding taste.** The least known pieces are often ones the shopper would skip, and a skip teaches the model little.
* **The mix does both jobs simply:** five plausible likes, three new looks.

## Read with care

* Simulated shoppers tap everything they like, with one slip in ten. Real people do not.
* The first direct version favoured likely taps because a tap counts more than a skip. That was found on the tuning half and corrected before the test.
* The test pieces were used in earlier evaluations. The shoppers and this question are new.
* An earlier run found the mix 2.9 points above random. Here it is 4.2 on styles and 2.9 on materials.

Rerun: `python -m evaluation.grids test`.
