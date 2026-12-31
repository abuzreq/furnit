# Is the summary on the Liked page true?

The page describes what the shop has learned in plain sentences, such as "You're drawn to warm-toned and weathered pieces". Every piece is scored between eight pairs of plain opposites (light and dark, rounded and straight, and so on) by the photo model. A trait is named only when the likes and the taste model's best-rated pieces across the shop agree. **No language model is involved.**

A claim counts as right when all pieces of the simulated shopper's taste differ from the shop's average in that direction. 100 shoppers per row, test half.

| Shopper | Screens | Told firmly | Firm claims right | Same claims, someone else's taste |
|---|---|---|---|---|
| Taps at random (styles) | 3 | 3% |  |  |
| Styles, 1 taste | 3 | 7% | 86% | 29% |
| Styles, 2 tastes | 3 | 7% | 86% | 0% |
| Taps at random (materials) | 3 | 9% |  |  |
| Materials, 1 taste | 3 | 17% | 88% | 35% |
| Materials, 2 tastes | 3 | 28% | 89% | 22% |
| Taps at random (styles) | 6 | 6% |  |  |
| Styles, 1 taste | 6 | 13% | 85% | 69% |
| Styles, 2 tastes | 6 | 18% | 83% | 6% |
| Taps at random (materials) | 6 | 22% |  |  |
| Materials, 1 taste | 6 | 40% | 98% | 40% |
| Materials, 2 tastes | 6 | 49% | 94% | 15% |

* **Firm claims are mostly right**, and few shoppers get one after three screens. Style tastes are visually loose, so they rarely earn one.
* **Weaker leanings are worded as such:** "Your likes lean towards ... so far. It's early to be sure." About a third of random tappers also get one, so they are hints and nothing more.
* The first version spoke too confidently: shoppers who tapped at random got nearly as many claims as real ones. The bar was raised after seeing that on these same shoppers, so treat the numbers as slightly optimistic.
* Some rows rest on very few shoppers (7 of 100 told firmly).

Rerun: `python -m evaluation.summary_eval`, then with `6`.
