# Datasets: what was checked, and which to use

Checked 2026-12-30. Counts marked "queried" were computed that day from public metadata. No image archive has been downloaded.

## Decision

* **Catalogue shown in the demo:** Amazon Berkeley Objects (ABO).
* **Style ground truth for evaluation:** ABO's own seller style labels first. DeepFurniture is a second, local-only test set, if its terms are acceptable to Ahmed.
* **Not usable now:** Bonn Furniture Styles. Its public pages are gone.

## Comparison

| | ABO | Bonn Furniture Styles | DeepFurniture | IKEA (Tautkute et al.) |
|---|---|---|---|---|
| Licence | CC BY 4.0, stated in the official README | None stated in the paper | Tagged AFL-3.0 on Hugging Face, but the project page asks for a signed agreement | No licence file. README: images belong to IKEA, non-commercial use only |
| Available | Yes, public bucket | No. Project and download pages both return 404 | Yes, on Hugging Face | Yes, on GitHub |
| Furniture | 5,749 distinct pieces (queried) | 90,298 images in 6 types (paper) | 17,853 core furniture items (queried) | 2,193 product photos |
| Style labels | Partial free text | 17 labels | 11 labels, often several per item | None |
| Other metadata | Colour, material, dimensions, brand, 3D models for some items | Material, colour, size text | Category only | Descriptions |
| Look | Real catalogue photos | Houzz product photos | 3D renders | Real catalogue photos |

## ABO

* **Licence conflict resolved.** The 2021 paper and the AWS registry say CC BY-NC 4.0. The official bucket's README and licence file (June and July 2023) say CC BY 4.0, and no NC licence file remains there. The bucket is the primary source, so CC BY 4.0 applies.
* **Attribution is required.** Credit Amazon.com for the data and images. Credit Guillaumin, Dideriksen, Deng, Arora (Amazon.com), Collins and Malik (UC Berkeley) for building the dataset. The demo and the video both need this credit.
* **Size after removing repeats.** There are about 7,600 listings across 16 furniture and lighting types, before deduplication. A public copy that keeps one entry per main image, with an English name, has 5,749: chairs 1,541, sofas 921, tables 709, light fixtures 463, lamps 457, stools 344, ottomans 335, shelves 203, others 776. Some colour variants probably remain.
* **There is no price field.** The interface can filter by category, material, colour and dimensions, but not price. Inventing prices would be misleading.
* **Style labels are thin.** About half the chair listings and 60% of the sofa listings have a `style` value, but many hold text such as "Sofa" or "Velvet". Exact matches on 11 common style names across chairs, sofas, tables, lamps and light fixtures give at least 1,247 listings:

| Modern | Transitional | Mid-century | Industrial | Contemporary | Rustic | Classic | Traditional | Glam | Scandinavian | Farmhouse |
|---|---|---|---|---|---|---|---|---|---|---|
| 332 | 328 | 179 | 121 | 90 | 83 | 53 | 33 | 23 | 3 | 2 |

  Two of the 60 lookups (Industrial lamps, Scandinavian lamps) timed out, so those two totals may be slightly low. These counts include marketplace repeats.
* **Catalogue bias.** Many pieces are Amazon house brands (Rivet, Stone & Beam, Ravenna Home). Scour indexes independent galleries and makers. The demo catalogue is therefore narrower and more mass-market than Scour's, and the video should say so.
* **Brands and missing fields (sampled 2026-12-30).** 1,648 distinct images, taken in blocks from 11 furniture types of the listings metadata. This is not a random sample, so treat the shares as rough. Five Amazon house brands (Stone & Beam, Rivet, Movian, AmazonBasics, Ravenna Home) make up about 78%. There are 45 brand spellings, and some are the same brand written differently, such as "AmazonBasics" and "Amazon Basics". So "More from this brand" will rarely run out, but a brand says little about style. Fields present: brand 100%, colour 90%, all three dimensions 87%, English name 81%, material 73%. The comparison table must handle blanks.
* **Images.** The small archive is 3.3 GB at 256 px. The original archive is 118 GB, so the demo should fetch only the originals it needs, one file at a time.

## Bonn Furniture Styles

* Both `cvml.comp.nus.edu.sg/furniture` and its `download.html` return 404. A search index still shows the old page, which sent the link by email after a request. The only route left is writing to the authors.
* Even if obtained, it is a weak answer key. Labels come from Houzz seller metadata, the paper calls the data "noisy", and its best style classifier reached 49% accuracy over 17 styles.

## DeepFurniture

* 24,742 items, of which 17,853 are cabinets, tables, chairs, lamps, beds or sofas. Images are about 0.95 GB.
* Four labels dominate the core items: modern 8,505, European/American 6,800, Nordic 5,342, Chinese 5,265. Many items have two or more labels.
* The Hugging Face account carries the paper author's name, but the AFL-3.0 tag and the project page's agreement form disagree. **Use it for local evaluation only, and do not show or deploy its images, until Ahmed is satisfied with the terms.**

## Sources

* ABO: [README](https://amazon-berkeley-objects.s3.amazonaws.com/README.md), [listing fields](https://amazon-berkeley-objects.s3.amazonaws.com/listings/README.md), [paper](https://arxiv.org/abs/2110.06199)
* ABO metadata copies used for counts: [hyper3labs](https://huggingface.co/datasets/hyper3labs/amazon-berkeley-objects), [Qdrant](https://huggingface.co/datasets/Qdrant/amazon-berkeley-objects-clip-ViT-B-32-embeddings)
* Bonn: [paper](https://arxiv.org/abs/1812.03570)
* DeepFurniture: [Hugging Face](https://huggingface.co/datasets/byliu/DeepFurniture), [project page](https://www.kujiale.com/festatic/furnitureSetRetrieval), [paper](https://arxiv.org/abs/1911.09299)
* IKEA: [GitHub](https://github.com/IvonaTau/ikea)
