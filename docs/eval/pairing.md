# Does "Find pieces to go with it" find pieces that go together?

**It finds pieces that belong to the same range far more often than chance: 86% against 7%.** The truth here is what makers themselves sell as one range, such as a sofa and a table both called "Andrews" from one brand. For 550 cases, does a piece of that range appear in the first 12 results of another furniture type?

| Way of comparing | Same range in the first 12 | Same colour group | Same material group |
|---|---|---|---|
| By chance | 7% | 14% | 26% |
| Photos as they are | 84% (80 to 87) | 27% | 35% |
| Photos, type average removed | 85% (82 to 88) | 29% | 35% |
| Taste features | 82% (79 to 85) | 27% | 35% |
| **The search as built** | **86% (83 to 89)** | 29% | 36% |

Brackets hold the 95% interval. The ways of comparing are about equal. The type average is removed because it also behaves well when no furniture type is named.

## Read with care

* A range is often photographed by one studio in one way. Some of the match may be the photography, not the design.
* Same range is not the same as good taste. Designers also pair by contrast, and this does not.
* Colour and material match only somewhat more often than chance. A blue sofa does not need a blue table, so that is not a fault by itself.

Rerun: `python -m evaluation.pairing`.
