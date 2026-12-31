export type Reaction = 1 | 0 | -1;

export type Card = {
  id: string;
  name: string;
  brand: string | null;
  type: string;
  width_cm: number | null;
  img: string;
  img_large: string;
  reaction: Reaction;
  saved: boolean;
};

export type Detail = Card & {
  material: string | null;
  colour: string | null;
  depth_cm: number | null;
  height_cm: number | null;
};

export type Counts = { liked: number; saved: number };

export type Meta = {
  types: { id: string; label: string; count: number }[];
  filters: {
    materials: string[];
    colours: string[];
    brands: { name: string; count: number }[];
    width: { min: number; max: number };
  };
  counts: Counts;
};

export type Feed = { feed: string; items: Card[]; has_more: boolean };

export type Exercise =
  | { session: string; step: 1 | 2 | 3; items: Card[]; done: false }
  | { done: true; counts: Counts };

export type Order = 'for_you' | 'match';
export type Understood = { key: string; label: string };
export type SearchResult = {
  items: Card[];
  answer: string | null;
  note: string | null;
  understood: Understood[];
  order: Order;
  can_personalise: boolean;
};

export type DirectionKey = 'similar' | 'brand' | 'likes' | 'unseen';
export type Explore = {
  center: Card;
  directions: { key: DirectionKey; label: string; items: Card[] }[];
};

export type Group = { id: string; name: string; items: Card[]; state: Reaction };
export type Liked = { groups: Group[]; others: Card[]; disliked: Card[]; can_undo: boolean };

export type Lab = { answers: number; gp: Card[]; average: Card[] };
