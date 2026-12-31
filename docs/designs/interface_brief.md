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
