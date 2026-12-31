# Does the search work?

Run on 2026-12-30. Rerun: `python -m evaluation.search_eval wishes`, then `names`, `styles`, `taste` and `report`.

**Checking each request against the listing is what makes the search reliable.** On 30 hand-written requests such as "couch in grey, max 180cm", the old photo-only search filled 55% of the first 12 places correctly. The new search fills 96%.

| Version | Requests with checkable parts | Range by name | Style words |
|---|---|---|---|
| Photos only (the old search) | 55% (46 to 64) | 0.02 | 25% (12 to 40) |
| Listing words only | 68% (58 to 78) | 0.97 | 64% (43 to 84) |
| Three ways, fused | 68% (58 to 78) | 0.88 | 49% (30 to 69) |
| Fused, then checked | 96% (92 to 99) | 1.00 | 49% (30 to 69) |
| Fused, checked, reranked | 96% (92 to 99) | 1.00 | 50% (30 to 70) |
| Chance | | | 17% (12 to 23) |

Brackets hold the 95% interval.

* **Requests with checkable parts:** share of the first 12 places filled correctly, out of what the shop could show.
* **Range by name:** 40 requests such as "andrews sofa". 1.00 means the first result is always from that range.
* **Style words:** 13 requests such as "rustic stool". Share of labelled pieces in the first 12 that carry that seller style label.

## What each step adds

* **Three ways of finding pieces.** Photo matching alone almost never finds a range by its name. Word matching alone cannot see what a piece looks like.
* **Checking** adds the most: sizes, types, brands and "not leather" are treated as firm.
* **Reranking shows no measurable gain here.** It runs only when a request has words that no rule understood: 4 of the 30 checkable requests, and it changed none of their scores. On style words it moved 49% to 50%, which is noise. It is kept for open requests such as "easy to clean sofa for a family with kids", and that benefit is unproven.
* **Putting likes first costs almost nothing.** Correct results went from 94% to 93%. For broad requests such as "sofa", pieces in the simulated shopper's own style went from 17% to 25% of the first 12. Those intervals overlap.

## Read these numbers with care

* The checkable requests are judged by the same listing fields the search reads, so a wrong listing counts as right for both. They were written by Claude, and two faults they showed ("isn't black", side tables under "console table") were fixed before the final run. Expect less on requests nobody has tried.
* The range test uses the same rule for what counts as a range name as the search does.
* Word matching alone wins on style words, 64% against 50%. Sellers often repeat their style label in the description, so this test favours words. The word weight was raised using a separate half of the style requests.
* Requests about pure looks ("calm and sculptural", "bold colourful statement piece") were judged by eye only. Colour and material moods work well. Vague moods are mixed: "airy and delicate" also returns a tufted ottoman.
* The answers come from rules and listing facts. A question outside the known forms gets results but no sentence.
