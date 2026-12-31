# Interface brief for Claude Design

For Checkpoint 2. The approved concept is in [concepts_brief.md](../../concepts_brief.md).

## What it is

A furniture shopping site for professional designers that learns one person's taste from what they pick. It should feel like a curated gallery with a well-made tool inside it. It should not feel like a quiz, a dating app or a research demo.

## Rules

* Never ask the visitor to name a style. Words appear only after the system has learned something.
* Every action changes something on screen at once.
* The furniture is the colour. The interface stays quiet around it.
* Photos are product shots, mostly on white, with mixed proportions. Long sofas and tall shelves must both sit well.
* Works on a laptop first, and on a phone.
* No prices, because the data has none. No invented reviews, ratings or stock levels.
* Do not claim accuracy or that the system "knows" the visitor. After ten answers it has a first impression.

## Flow

1. **Arrive.** One line of purpose and one button. A second route opens a sample profile, clearly labelled as a sample.
2. **Grids.** Two or three screens of 8 pieces: "Tap anything you'd live with." Any number of taps, including none.
3. **Pairs.** Six to eight pairs of the same furniture type, with "neither".
4. **First impression.** The profile appears: one or more tastes, each shown as a strip of pieces.
5. **Browse.** A feed ordered by the profile. Like, save and "not for me" on each piece.
6. **Profile.** Open at any time to see and correct it, then return to the same place in the feed.

## Components

| Component | Must have |
|---|---|
| Feed | Varied photo sizes, like, save, "not for me". Cards already on screen do not move when the profile updates |
| Piece view | Larger photo, maker, material, colour, dimensions, "more like this". First to be simplified if time runs short |
| Taste exercise | Grids and pairs, progress without numbers that feel like a test, skip, and a way to return later |
| Profile: tastes | One to four tastes as image strips. "One clear taste so far" is a valid state |
| Profile: map | Small photos placed by similarity and tinted by predicted appeal. "Not known yet" looks different from "disliked" |
| Profile: corrections | Image strips running from one look to its opposite, with a short caption. Every correction can be undone |
| Surprise dial | States its effect as a number, such as "3 of 12 are surprises". Zero means none |
| Surprise pieces | Quietly marked in the feed, with a link to the taste they stretch from |
| Search and filters | Type, material, colour, dimensions. First to be cut |
| Developer panel | Hidden, for the video. Switches between the main model and the simple one, and shows both results for the same answers |
| Credits | Amazon Berkeley Objects, CC BY 4.0 |

## Wanted

Two or three layouts that differ in structure, not only in colour. For each: the exercise, the feed with the dial, and the profile.

## Layouts drawn on 2026-12-30

Canvas, private to Ahmed: https://claude.ai/artifact/Nb16UonnYL6448fakS9N6s

| Option | Structure | For | Against | Effect on the stack |
|---|---|---|---|---|
| A. Shelves | One shelf per taste, plus "New to you". Profile on its own page | Shows mixed tastes most plainly. Quickest to build. Works without a map | Learning is less visible while shopping. A wrong taste split is very exposed | None |
| B. Side by side | Shop on the left, a live taste panel on the right | Every like visibly changes something, which suits the video | Less room for furniture. The panel needs its own phone design | None. The server returns a small profile summary after each action |
| C. Atlas | The map is the shop | Most distinctive. Closest to Ahmed's earlier work | Hardest to scan and to build. The map is third in the cut order, but here it cannot be cut | Needs a pan-and-zoom drawing library for thousands of photos |

**Proposed:** B, opening with A's full-screen grids. If time runs short, drop the panel's map and keep its taste strips.

Not drawn yet: phone layouts, the piece view, filters beyond search, and the "return to the exercise" entry point outside the profile. The pictures are stand-ins, so layouts still need a check with real ABO photos.
