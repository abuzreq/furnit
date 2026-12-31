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

## Second round, 2026-12-30: a simpler shop

This replaces the three layouts above. Where this section and anything earlier differ, this section wins.

**Ahmed's direction:** simpler, and close to typical catalogue shopping. Search by image or description, or just browse. Nothing technical on screen, so no maps of similarity or taste. Add an explore mode: one piece in the middle, with smaller pieces around the edge in directions such as similar looks, same brand, same taste and not seen before.

| Screen | What it does |
|---|---|
| Shop | Categories, filters and a photo grid. "Familiar / A mix / More new" replaces the surprise dial. A few pieces are marked "New to you" |
| Search | A description, a photo, or a photo plus words such as "in lighter wood" |
| A piece | Details, Save, Like, Not for me, "Looks similar", and "Explore from this piece" |
| Explore | One large piece. Four directions: looks similar, more from this brand, your taste, new to you. Picking a small piece moves it to the middle. Back retraces the path |
| Start with pictures | Optional grids of eight. Offered from the shop, not forced on the first visit |
| Your taste | Groups of photos with plain names. More like this, Less like this, Remove, Undo |

**Dropped:** the taste map, the preference heatmap, the live side panel and the trait sliders. The brief asked for the map and heatmap; Ahmed's direction overrides that. The hidden comparison panel stays, for the video only.

**How explore teaches the model:** picking a small piece is weak evidence, because people also click from curiosity. Like, Save and Not for me stay the strong evidence. To settle in the design doc.

### Effects on earlier decisions

* **Search moves from "first to cut" to core.** This reverses the cut order in `concepts_brief.md`. The dropped map gives some of that time back.
* **The server must run the image and text model live.** Photos and descriptions have to be turned into embeddings when they arrive. This reverses decision 9 in `concepts_brief.md` (PyTorch stays out of the container). It needs more memory, so check the size before choosing a host. 512 MB is unlikely to be enough.
* **One model must handle both pictures and words**, so the choice is limited to image-and-text models such as CLIP or SigLIP.
* **Uploaded photos:** use them for the search, then discard them. Limit file size and type.
* **"More from this brand" needs a check.** ABO has a brand field, but many pieces are Amazon house brands. Count pieces per brand, and hide this direction when a brand has too few.
* **Proposed new cut order:** phone version of Explore, filters other than type, combining a photo with words, the Saved page.

## Checkpoint 2: approved by Ahmed on 2026-12-30, with these changes

The simpler shop with Explore is the approved layout. Where this section and anything earlier differ, this section wins.

**Decided by Ahmed**

* The tool is called **Furnit**.
* Like and dislike are icons (thumbs up and down).
* No "New to you" labels on pieces.
* "Your taste" is renamed **Liked**.
* The shop callout reads "Not sure where to start?" and "Pick a few pieces so we can recommend more."
* **Saving is separate from liking.** Saving is like adding to a shopping cart: it builds a collection to present to clients. Saved includes a side-by-side comparison.

**Chosen while redrawing, open to change**

* The "Familiar / A mix / More new" switch is removed, because Ahmed was unsure about it. The shop mixes in a few less familiar pieces without marking them. The server still records which ones they were, so the surprise like rate can be measured.
* Explore's four directions are "Looks similar", "More from [brand]", "Based on your likes" and "Not seen yet".
* The comparison holds up to three pieces: photo, type, material, colour, width, depth and height. There is no price, because the dataset has none.
* "Present to client" opens a clean page with the compared pieces and no shop controls.

**For the design doc to settle**

* **Do saves teach the model?** Proposed: no. A piece saved for a client may not be the designer's own taste, and the profile is meant to be personal. This changes the build brief, which counts saves as a signal, and the save row in `preference_research.md`.
* **One collection or several?** Proposed: one for the demo. It is a shortlist, not a client profile, so "no client projects" still holds.
* **Undoing a dislike.** Disliked pieces fade, then stop being recommended. They need a way back, such as a short list on the Liked page.
* **Sharing the client page.** Proposed: show it on the designer's own screen only. A link for clients would need access control.
* **Missing details.** ABO does not fill every field for every piece, so the comparison must handle blanks.

**Proposed cut order:** phone version of Explore, filters other than type, combining a photo with words, the client page. Saved and its comparison are no longer on the cut list.
