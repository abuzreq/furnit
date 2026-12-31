# Furniture taste demo: learning one designer's taste from visual choices

* **Author:** Ahmed Abuzuraiq
* **Date:** 2026-12-30

* **Status:** Checkpoint 1 approved by the author on 2026-12-30.

> **Untested claim.** The author chose to skip the offline test before interface design. Nobody has yet shown that the GP beats an averaged taste vector for mixed tastes, or that the image embeddings separate furniture styles. The specs, interface and video must treat both as open until the evaluation milestone reports. This approval also accepts the recommendations and proposed answers below. The host remains undecided until Checkpoint 3.

## Overview

The demo learns one designer's personal furniture taste from what they pick, without asking them to name a style or fill in a questionnaire. It is part of a job application to Scour, a furniture search engine for designers, and is to be shared on 2026-12-31.

A visitor taps pieces in two or three grids of 8, answers 6 to 8 follow-up pairs, then browses a feed that keeps learning. A dial controls how many surprise pieces appear, and a profile view shows what was learned. The catalogue is 4,728 furniture pieces from Amazon Berkeley Objects (ABO).

The model is a pairwise Gaussian process (GP) over image embeddings. Each piece has an unknown appeal score, similar-looking pieces get similar scores, and each choice says one score is higher than another. The kernel (the rule for how similar two pieces are) has two parts: a linear part for broad trends and a local part (Matérn-5/2) that can hold separate pockets of taste.

The claim under test is that this model does better than one averaged taste vector for people with mixed tastes.

**Outcome of the review:** seven reviewers with separate lenses read the concept and the three research files. None recommends dropping the GP. They do recommend changing what surrounds it before the specs are final:

1. **The comparison cannot yet support the claim.** It changes the model and the questions at the same time.
2. **The claim itself may turn out false,** and there is no plan for that result.
3. **The grid instruction and the model disagree** about what a tap means.
4. **No host is chosen,** and deployment needs the author's approval.

## Analysis

File references: **PG** = `docs/research/pairwise_gp.md`, **PR** = `docs/research/preference_research.md`, **DS** = `docs/research/datasets.md`. Numbers after the colon are lines. Statements marked *(inferred)* are reviewer reasoning that nobody has tested.

### Reviewer status

| Reviewer | Status |
| --- | --- |
| `egm-design` | completed |
| `egm-codebase-details` (technical claims and library reuse, as there is no code) | completed |
| `egm-zoom-out` | completed |
| `egm-comprehension` | completed |
| `egm-implementation-readiness` | completed |
| `egm-structural` | completed |
| `egm-inventive-catalyst` | completed |

All seven reported reading their persona and all three context files. None had web access, so no paper, licence, live dataset count or hosting term was checked.

### Blockers

**1. The comparison does not isolate the model.** Raised by all seven.

* The GP asks its own chosen questions while the baseline gets random ones (PG:76, PR:13). A win could come from better questions.
* The kernel is tuned on simulated users (PG:43) and then judged on simulated users, with no stated separation.
* At most 1,081 pieces have usable style labels, only among chairs, sofas and tables, and that count includes repeats (PG:71). That is under 23% of the catalogue. A simulated user defined by labels cannot react to the rest.
* No measure of success and no rule for a tie is written down.
* Colour variants probably remain (DS:26). A near-copy of a training piece in the test set would favour the local part of the kernel.

*Recommended:* record each simulated session once and give every model the same answers. Use only distinct, labelled pieces. Keep variants of one piece on the same side of the split. Tune on some people and pieces, test on others. Report two numbers: how many of the top results match the person, and how many match their **less-served** taste. The second number tests the claim directly. Report the effect of question choice separately.

**2. The claim may fail for a geometric reason.** The need for a plan was raised by all seven; the geometry by design, codebase-details, implementation-readiness, structural and inventive-catalyst.

* PR:20 says an average lands between two tastes and serves neither. With many dimensions this need not hurt. If two tastes point in unrelated directions, their average still has a similarity of about 0.71 to both, and about 0 to unrelated pieces.
* The average does fail when the tastes point in opposite directions, or when many pieces sit between them and outrank both.
* PG:10 covers a tie for single-taste people only.

*Recommended:* run the offline comparison before building screens. Agree the wording for a win, a tie and a loss in advance. A sharper version of the claim is: "an average over-ranks in-between pieces and under-serves one of the tastes."

**3. The suggested length scale may cancel the part being tested.** Raised by codebase-details, design, zoom-out and inventive-catalyst.

The length scale sets how far apart two pieces can be and still count as similar. PG:42 starts it at the median distance between pieces, while PG:24 warns that a long scale merges tastes. At the median distance, a typical pair would still have a correlation of about 0.52. At half the median the figure is about 0.14.

*Recommended:* treat the median as the upper end, not the starting point. Search roughly 0.3 to 1.0 times the median on tuning users, then freeze it.

**4. A grid tap has two meanings.** Raised by all seven.

"Tap what you'd live with" invites several taps. The model assumes one pick that beats the other seven (PR:30, PG:46). A single pick also forces someone with two tastes to hide one on every screen.

*Recommended:* allow any number of taps, including none. A tapped piece counts as above neutral. Untapped pieces share one small, capped negative weight.

**5. No host is chosen (PG:72).** Raised by six; codebase-details raised only host speed and storage.

This is the largest schedule risk that a build agent cannot remove.

*Recommended:* the author decides on host, account, spending limit and permission to deploy before the build starts. The first build step then puts a near-empty page live. A recorded walkthrough is the fallback.

**6. Nobody has checked that the embeddings can see the styles.** Raised as a go or no-go gate by implementation-readiness, zoom-out and codebase-details.

If pieces with the same style label are not near each other, every model fails on the simulated users and the comparison says nothing. With the label mix in PG:71, chance agreement is about 19%.

*Recommended:* test this first, both within a furniture type and **across** types (are a rustic chair's nearest tables rustic?).

### Major findings

* **Fewer answers than assumed.** The flow gives 8 to 11 actions. PG:23 rates the model for 10 to 20, and PG:43 assumes 15. Test at 8 and 11, plus later points after browsing.
* **The dial at zero would still surprise people.** Thompson sampling (ranking by one random but plausible version of the user's taste) explores in every slot. Dial zero should mean ranking by best guess only, and cards already on screen should not move.
* **"Less rustic" sits awkwardly with "never from style labels".** State the promise as "we never ask you to name a style". Make image strips the control and words the caption. Seller labels stay in the evaluation only.
* **Neutral currently equals average.** With the zero reference in PG:41, the model starts by expecting people to like half the catalogue. Design and codebase-details suggest a starting point slightly below zero.
* **Skips can outweigh likes.** At the weights in PR:91-92, 24 skipped pieces total 2.4 and three likes total 2.1. A cap is mentioned but has no value.
* **EUBO can miss the second taste** (PG:44). EUBO picks pairs where at least one piece is likely to appeal. Reserve two pairs for areas not yet shown, as a fixed rule.
* **The map is not read "directly from the model"** (PG:29, PR:66). The model works in about 48 dimensions and the map has two. Colour the pieces themselves, and show "not known yet" differently from "disliked".
* **Clusters and traits can overclaim after about ten answers.** Allow "one clear taste so far" and set a minimum amount of evidence.
* **Visitors are not separated.** Two people opening the link could train the same profile. Use an anonymous profile per browser and a visible "start again".
* **A busy reviewer may never see the best part.** Offer a finished example profile, labelled as a sample.
* **Trait names need the same preparation as images.** Use the difference between two phrases ("rustic furniture" minus "furniture"), pass it through the same PCA, and check the top and bottom pieces by eye.
* **Long sessions slow down.** Refits took 405 ms at 224 observations and 748 ms at 449, on the laptop (PG:57-58). The shortlist of 400 (PG:62) has no selection rule, and choosing by score alone would remove surprises and second tastes.
* **256 px images (PG:70) may look soft to designers** *(inferred)*. Use them for embeddings and fetch larger copies for display.
* **Required credit is missing from the concept.** ABO must be credited in the demo and the video (DS:25).

### Contradictions and how to resolve them

| Trade-off | Resolution | What it costs |
| --- | --- | --- |
| Short exercise, or enough signal | Several taps per grid, with no extra screens | Some people tap nearly everything, so weight per grid is capped |
| Surprise, or relevance | Only dial-controlled slots explore. Each surprise is labelled with its link to a known taste | Ordinary slots explore less, so the default should be above zero |
| Honest tie, or impressive demo | Show the visitor's own answers through both models, side by side. A tie becomes visible, not hidden | It is an illustration and must be labelled as such, not as evidence |
| Rich profile, or one-run build | Store only an ordered list of the visitor's actions and compute everything from it. Undo, replay, sample profiles and the comparison share one path | The model is refitted from the list each time |
| Learning from every click, or staying fast | The kernel is frozen, so its heavy maths can be done once offline | Up to 179 MB in memory for the exact table, or an approximation that must be checked |

The ideal result is a profile view and a comparison with no logic of their own, both reading from the same list of actions and the same scores.

### Where the reviewers disagree

| Question | Positions |
| --- | --- |
| Keep Thompson sampling in the feed? | Zoom-out, design and inventive-catalyst would take it out of ordinary slots. Codebase-details keeps it but switches it off at dial zero. All who raised it agree on dial zero |
| Keep SQLite? | Zoom-out would keep the answers in the browser and drop the database. Design, structural, codebase-details and inventive-catalyst want a server-side action list. Implementation-readiness wants both |
| How should "less rustic" work? | Zoom-out: no words, only "more/less like this". Design: a visible adjustment to the final score. Structural and implementation-readiness: a few artificial comparisons, as in PG:45 |
| Add a "both" answer to pairs? | Design and inventive-catalyst: yes. Comprehension: "neither appeals" plus "can't choose". The rest keep "neither" only |
| May a grid mix furniture types? | Design and codebase-details: one type per grid. Structural: mixed grids, same-type pairs. Everyone who raised pairs wants one type per pair |
| Learn from passive skips? | Design, zoom-out, comprehension and inventive-catalyst prefer a "not for me" button. Implementation-readiness and codebase-details accept passive skips with a cap |
| Is a fourth, simple rival needed? | Design, zoom-out, structural and inventive-catalyst want "score by the nearest liked piece". The other three did not raise it |
| How to keep the model fast? | Codebase-details: exact kernel computed once. Inventive-catalyst: a 256-column approximation if it passes a check. Design and implementation-readiness: hold the approximation in reserve |
| What gets cut after search, filters and product pages? | Zoom-out and structural cut word-based corrections or traits first. Implementation-readiness cuts map animation and large images first |

### Errors and conflicts in the research files

**Still live**

* **PG:42 against PG:24:** the length-scale starting point works against the file's own warning.
* **PR:54:** the within-category test cannot show whether centring stops "chair versus sofa" from dominating. Subtracting one average from every chair leaves the distances between chairs unchanged. A cross-category test is needed.
* **PG:15 against PG:42 and PG:44:** PG:15 describes embeddings that are already normalised and offers EUBO *or* Thompson sampling. The later lines say to normalise last and call the two complements.
* **PG:23 and PG:43:** 10 to 20 and 15 choices, against 8 to 11 in the flow.
* **PR:20:** the lead example is industrial plus Scandinavian, but Scandinavian has 3 labels and PR:103 rules it out.
* **DS:28:** says 12 style names; the table lists 11. The twelfth is not named.
* **PG:9:** "distinct pieces" means distinct main images. DS:26 says colour variants probably remain.
* **PG:53:** a 95th percentile from 12 runs is close to the single slowest run.
* **PR:40 and PR:70:** marked [R] for "read in the paper's text", yet both say the numbers came from an extracted summary.

**Out of date, replaced by PG**

* 5,749 pieces (PR:63, 118, 120) is now 4,728.
* 1,247 labels (PR:103) includes lamps and light fixtures. The furniture figure is 1,081.
* Postgres with pgvector (PR:111), the RBF kernel (PR:66) and pair choice by expected information (PR:74) are replaced.
* PR:66 says growing cost "does not matter" at a few hundred choices. PG:57-60 measured that it does.
* DS:36 plans original images; PG:70 plans 256 px.

The category totals (4,728 and 5,749) and label totals (1,081 and 1,247) add up.

## Goals vs. Non-Goals

**In-scope goals**

* One personal taste profile per designer, learned from visual choices.
* Two or three grids of 8, then 6 to 8 adaptive pairs with a "neither" option.
* A feed that visibly updates as the visitor reacts.
* A surprise dial.
* A profile view with taste clusters, an embedding map, plain-language traits and undoable corrections.
* A comparison on simulated users that reports a tie or a loss as plainly as a win.
* Visible credit to ABO's owners and builders.
* A build that fits the author's limit of 3 to 5 hours. No reviewer could confirm that the scope fits, and nothing in the files measures it.

**Out-of-scope non-goals: set by the author**

* Client or project profiles.
* Non-furniture pieces such as lamps, light fixtures and mirrors.

**Out-of-scope non-goals: proposed, awaiting approval**

* A chat assistant.
* Learning from other designers.
* A separate taste per furniture type. State this as a known limit.
* Price filters, because ABO has no prices (DS:27).
* DeepFurniture as a second test set.
* Claims about real people. Simulated users support only "works better for simulated mixed tastes".

**First to be cut if time runs short:** search, filters and product pages. PG:11 records this as the author's requirement. If product pages go, keep a simple enlarged view so a click is not a dead end.

## Alternatives Weighed

Only the first two rejections come from the author. Every other one is a proposal that the author has not approved.

| Alternative | Status | Reason |
| --- | --- | --- |
| Client or project profiles | **Rejected by author** | The profile is for personal taste only |
| Lighting, mirrors and other non-furniture | **Rejected by author** | The catalogue is furniture only |
| Averaged taste vector (Rocchio) as the main model | Proposed rejection | Holds one direction and no uncertainty. Kept as the baseline |
| Linear-only GP as the main model | Proposed rejection, reversible | May be as accurate with so few answers (PR:68). Kept as a comparison and as the fallback if the local part does not help |
| "Nearest liked piece" as the main model | Proposed rejection, reversible | Holds several tastes but gives no uncertainty for choosing pairs. Proposed as an added baseline |
| One separate model per taste | Proposed rejection | Hard to tell which taste made a given choice (PR:64) |
| One pick per grid | Proposed rejection | Hides second tastes and contradicts the on-screen wording |
| Swiping as the main exercise | Proposed rejection | Repetitive, and gives one yes or no per action (PR:28) |
| Ranking a small set | Proposed rejection | High effort (PR:31) |
| Sliders or the map as onboarding | Proposed rejection | Better suited to correcting and viewing a profile (PR:32-33) |
| Thompson sampling in every feed slot | Proposed rejection | Works against the dial. Reviewers differ on how much to keep |
| Learning from dwell time | Proposed rejection | Cannot tell interest from confusion (PR:128) |
| BoTorch as the live engine | Proposed rejection | Not installed, and the model is about 100 lines in NumPy (PG:67). Useful as an offline check of plain comparisons |
| Postgres with pgvector, Qdrant or Pinecone | Proposed rejection | No benefit at 4,728 pieces. pgvector is the growth path to mention |
| Browser-only profile with no database | Proposed rejection, reviewers split | Simpler, but the server-side action list makes problems easier to trace |
| DINOv2 embeddings | Proposed rejection | No text side, so it cannot name traits even if it wins the style test |
| Bonn Furniture Styles | Proposed rejection | Pages return 404, and the labels are noisy (DS:40-41) |
| Chat assistant | Proposed rejection | Trait controls cover its main use (PR:98) |
| One spec for each module or feature | Proposed rejection | Repeats shared rules. Two specs and a short contracts file are suggested instead |

## Key Decisions & Staging for Next Steps

### Settled by the author

* One personal profile per designer, with no client projects.
* ABO, furniture only.
* A pairwise GP over image embeddings as the starting approach, open to challenge.
* A build of 3 to 5 hours in one run after the specs are final, shared on 2026-12-31.
* Recorded in PG:10-11 as the author's requirements: report a single-taste tie openly, and cut search, filters and product pages first.

### Recommended, awaiting approval

1. **Grid:** any number of taps, including none.
2. **Vector steps:** subtract the category average, apply PCA to 48 dimensions, then normalise. Merge bed frames with beds before averaging.
3. **Kernel:** search length scales below the median on tuning users, then freeze every setting.
4. **Baselines:** Rocchio (using rejected pieces too), linear-only GP and nearest liked piece, all given the same answers.
5. **Success measure:** match rate in the top results, plus the share for the less-served taste, at several rates of wrong answers. Fix the tie rule before seeing results.
6. **Pairs:** one furniture type per pair, with two pairs reserved for unexplored areas.
7. **Feed:** dial zero means best guess only. The dial states its number, such as "3 of 12 are surprises".
8. **Profile data:** an ordered list of actions is the only source of truth. Corrections and undo are entries in it.
9. **Server contents:** embeddings, trait directions, map positions and evaluation results are computed offline, so PyTorch stays out of the container. Seller labels stay out too.
10. **Keeping the engine private:** the server never returns embeddings or kernel settings, FastAPI's public docs pages are off, and no source maps are shipped.
11. **Spec structure:** one spec for the engine and evidence, one for the app, and a short contracts file holding the list of decisions and their status.

### Questions only the author can answer

1. Which host, on what budget, and may the build deploy to it?
2. What should the demo say if the baseline ties or wins on **mixed** tastes?
3. Should "less rustic" stay as a worded control, or become "less like this" on images?
4. After search, filters and product pages, what is cut next?
5. Who records the walkthrough video, and does it fall inside the 3 to 5 hours? `docs/demo_notes.md` plans one, but the concept does not mention it.

### Proposed answers to those questions

Written after the review, for the author to accept or change.

1. **Host:** see the table below. Proposed: one private container on Fly.io, with a tunnel from the laptop as the fallback.
2. **If the claim fails on mixed tastes:** say so, and present the GP for what else it provides: it knows what it is unsure of, chooses its own questions, and handles "neither", likes and corrections in one model. If it adds nothing measurable at all, ship the linear-only GP and tell that story.
3. **"Less rustic":** image strips are the control, with a short caption. No list of style names.
4. **Next cuts, in order:** map animation, worded traits, the map itself (keep the taste clusters as image strips).
5. **Video:** the author records it, outside the build time. The build ends with a script.

| Host | For | Against |
| --- | --- | --- |
| Fly.io, one container | Stays up when the laptop is off. Builds from the local folder, so no code repository is needed | Paid: no general free tier for new customers. Needs an account. Cost for a 1 GB machine not yet checked |
| Render, one container | Predictable monthly price ($7 for 512 MB) | 512 MB may be tight. Needs a repository or an image registry, which must be private |
| Cloudflare quick tunnel to the laptop | No account or cost. Code never leaves the laptop | The laptop must stay on, the address changes at each restart, there is no access control, and Cloudflare offers no uptime guarantee |

### Checked after the review

* The 0.71 figure was recomputed for 16, 32, 48 and 64 dimensions and holds in all of them (0.70 to 0.71). In 48 dimensions, 99% of unrelated pieces score below 0.34, so an average can still rank both tastes above most of the catalogue.
* The 0.52 correlation at the median distance was recomputed and holds.
* The live errors listed above have been corrected in the research files. Their line numbers here refer to the versions before that correction.

### Proposed stages

| Stage | Work | Move on when |
| --- | --- | --- |
| 0. Before the specs are final | Host decision. Count distinct labelled pieces by style. Embed the images. Run the style check, then the offline comparison | The embeddings beat chance on style, and the result of the claim is known |
| 1. Foundation | Near-empty page live on the host. Engine with tests. Action list | A chosen piece's score rises, "neither" lowers both, and undo restores the earlier state |
| 2. First full path | Grids, pairs and a live feed, deployed | A visitor can finish on the public link, on phone and laptop, and two visitors do not affect each other |
| 3. Profile and dial | Clusters as image strips, then the map, traits and corrections | A correction and its undo visibly change the feed, and dial zero shows no surprises |
| 4. Evidence and release | Comparison page, sample profile, credits | Credits are visible and the last good version is frozen before the link is shared |

**Changed by the author:** Stage 0's embedding check and offline comparison were skipped. The embedding check moves to the data milestone and the comparison to the evaluation milestone. The original reasoning was: Stage 0 comes first because it holds the two results most likely to change the specs: whether the embeddings see style at all, and whether the claim holds.
