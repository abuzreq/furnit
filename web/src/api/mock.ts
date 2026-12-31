// A small stand-in for the server, for work on the front end alone (VITE_MOCK=1).
// To try the failure messages: sessionStorage.setItem('mock-fail', '1')
import type { Card, Counts, Detail, Reaction } from './types';

type Piece = Omit<Detail, 'reaction' | 'saved'> & { material_group: string; colour_group: string };

const INK = '#3b3d3b';

function draw(kind: string, fill: string, v: number): string {
  const r = (x: number, y: number, w: number, h: number, c = fill, round = 6) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${round}" fill="${c}"/>`;
  let box = '0 0 300 300';
  let body = '';
  if (kind === 'chairs') body = r(95, 50, 110, 110, fill, 14 + v * 14) + r(80, 160, 140, 30) + r(92, 188, 10, 80, INK) + r(198, 188, 10, 80, INK);
  else if (kind === 'sofas') {
    box = '0 0 400 190';
    body = r(50, 40, 300, 80, fill, 16 + v * 8) + r(25, 80, 50, 70) + r(325, 80, 50, 70) + r(60, 110, 280, 40) + r(55, 148, 10, 22, INK, 2) + r(335, 148, 10, 22, INK, 2);
  } else if (kind === 'tables' || kind === 'desks') {
    box = '0 0 380 220';
    body = r(30, 50, 320, 18) + r(50, 68, 12, 130, INK) + r(318, 68, 12, 130, INK) + (kind === 'desks' ? r(230, 68, 90, 40) : r(62, 150, 256, 7, INK));
  } else if (kind === 'storage') {
    box = v ? '0 0 260 340' : '0 0 400 210';
    body = v
      ? r(50, 30, 160, 270, fill, 60) + r(128, 40, 3, 250, '#fff', 0) + r(112, 160, 6, 30, INK, 2) + r(142, 160, 6, 30, INK, 2) + r(62, 298, 10, 24, INK, 2) + r(188, 298, 10, 24, INK, 2)
      : r(40, 50, 320, 100) + r(150, 65, 100, 32, '#ffffff55') + r(150, 105, 100, 32, '#ffffff55') + r(60, 148, 10, 45, INK, 2) + r(330, 148, 10, 45, INK, 2);
  } else if (kind === 'beds') {
    box = '0 0 400 230';
    body = r(40, 30, 40, 160) + r(70, 105, 290, 55, '#d9d4ca') + r(90, 85, 80, 28, '#cfc9bd', 14) + r(70, 150, 300, 30) + r(75, 180, 12, 25, INK, 2) + r(345, 180, 12, 25, INK, 2);
  } else body = r(75, 70, 150, 34, fill, 10 + v * 14) + r(90, 104, 10, 160, INK) + r(200, 104, 10, 160, INK) + r(95, 190, 110, 7, INK);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}" width="${box.split(' ')[2]}" height="${box.split(' ')[3]}"><rect width="100%" height="100%" fill="#fff"/>${body}</svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}

const TYPES: [string, string, string[]][] = [
  ['chairs', 'Chairs', ['Shell chair', 'Dining chair', 'Lounge chair']],
  ['sofas', 'Sofas', ['Open-frame sofa', 'Deep sofa', 'Two-seat sofa']],
  ['tables', 'Tables', ['Trestle table', 'Plank table', 'Side table']],
  ['storage', 'Storage', ['Slatted sideboard', 'Arched cabinet', 'Low dresser']],
  ['beds', 'Beds', ['Platform bed', 'Panel bed', 'Day bed']],
  ['desks', 'Desks', ['Writing desk', 'Work desk', 'Corner desk']],
  ['stools', 'Stools and benches', ['Counter stool', 'Bench', 'Ottoman']],
];
const LOOKS: [string, string, string, string][] = [
  ['#8a5533', 'Walnut', 'brown', 'wood'],
  ['#3e6b74', 'Teal wool', 'blue', 'fabric'],
  ['#c59a5f', 'Oak', 'wood', 'wood'],
  ['#6f7b62', 'Sage linen', 'green', 'fabric'],
  ['#7d2a33', 'Oxblood leather', 'red', 'leather'],
  ['#c8962f', 'Ochre velvet', 'yellow', 'velvet'],
  ['#5d6163', 'Powder-coated steel', 'grey', 'metal'],
  ['#d8c9ad', 'Cream bouclé', 'cream', 'fabric'],
];
const BRANDS = ['Norrby', 'Tarn & Co', 'Haldane', null];

const PIECES: Piece[] = Array.from({ length: 84 }, (_, i) => {
  const [type, , names] = TYPES[i % TYPES.length];
  const look = LOOKS[(i * 3 + Math.floor(i / 7)) % LOOKS.length];
  const v = Math.floor(i / 7) % 2;
  const img = draw(type, look[0], type === 'storage' ? Math.floor(i / 21) % 2 : v);
  const width = i % 17 === 5 ? null : 40 + ((i * 37) % 200);
  return {
    id: `M${String(i).padStart(3, '0')}`,
    name: names[Math.floor(i / 7) % 3],
    brand: BRANDS[(i + Math.floor(i / 5)) % BRANDS.length],
    type,
    material: i % 11 === 3 ? null : look[1],
    colour: look[2][0].toUpperCase() + look[2].slice(1),
    colour_group: look[2],
    material_group: look[3],
    width_cm: width,
    depth_cm: i % 9 === 4 ? null : 40 + ((i * 13) % 60),
    height_cm: i % 13 === 6 ? null : 42 + ((i * 29) % 150),
    img,
    img_large: img,
  };
});
PIECES[1].name = 'Andrews sofa'; // so that the example question has an answer
const byId = new Map(PIECES.map((p) => [p.id, p]));

type Action =
  | { kind: 'react'; id: string; value: Reaction }
  | { kind: 'grid'; tapped: string[] }
  | { kind: 'group'; ids: string[]; value: 1 | -1 };
type State = { actions: Action[]; saved: string[] };

const state: State = JSON.parse(sessionStorage.getItem('mock-state') || 'null') ?? { actions: [], saved: [] };
const persist = () => sessionStorage.setItem('mock-state', JSON.stringify(state));
const feeds = new Map<string, Set<string>>();
const sessions = new Map<string, { step: number; tapped: string[]; shown: string[] }>();

function reactions(): Map<string, Reaction> {
  const m = new Map<string, Reaction>();
  for (const a of state.actions) {
    if (a.kind === 'react') m.set(a.id, a.value);
    if (a.kind === 'grid') a.tapped.forEach((id) => m.set(id, 1));
  }
  return m;
}
const counts = (): Counts => ({ liked: [...reactions().values()].filter((v) => v === 1).length, saved: state.saved.length });

function card(p: Piece): Card {
  const { id, name, brand, type, width_cm, img, img_large } = p;
  return { id, name, brand, type, width_cm, img, img_large, reaction: reactions().get(id) ?? 0, saved: state.saved.includes(id) };
}
function detail(p: Piece): Detail {
  return { ...card(p), material: p.material, colour: p.colour, depth_cm: p.depth_cm, height_cm: p.height_cm };
}

const spread = (list: Piece[]) => [...list].sort((a, b) => hash(a.id) - hash(b.id));
const hash = (s: string) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 997, 7);

function ranked(list: Piece[]): Piece[] {
  const r = reactions();
  const liked = [...r].filter(([, v]) => v === 1).map(([id]) => byId.get(id)!);
  const score = (p: Piece) => liked.filter((l) => l.colour_group === p.colour_group).length * 1000 + hash(p.id);
  return list.filter((p) => r.get(p.id) !== -1).sort((a, b) => score(b) - score(a));
}

/** The Shop's filters, also used by Explore. */
const matching = (q: URLSearchParams) => (p: Piece) =>
  (!q.get('type') || p.type === q.get('type')) &&
  (!q.get('material') || p.material_group === q.get('material')) &&
  (!q.get('colour') || p.colour_group === q.get('colour')) &&
  (!q.get('brand') || p.brand === q.get('brand')) &&
  (!q.get('width_max') || (p.width_cm !== null && p.width_cm <= Number(q.get('width_max'))));

// A few simple rules in place of the real search.
function search(form: FormData) {
  const text = String(form.get('text') ?? '').trim().toLowerCase();
  const ignore = String(form.get('ignore') ?? '').split(',');
  const order = form.get('order') === 'match' ? 'match' : 'for_you';
  const words = text.split(/[^a-z0-9]+/).filter(Boolean);
  const found: { key: string; label: string; test: (p: Piece) => boolean; firm: boolean }[] = [];
  const type = TYPES.find(([id]) => words.includes(id) || words.includes(id.replace(/s$/, '')));
  if (type) found.push({ key: 'type', label: type[1], test: (p) => p.type === type[0], firm: true });
  const width = text.match(/under (\d+) ?cm/);
  if (width) found.push({ key: 'width', label: `Up to ${width[1]} cm wide`, test: (p) => p.width_cm !== null && p.width_cm <= Number(width[1]), firm: true });
  for (const [key, field] of [['colour', 'colour_group'], ['material', 'material_group']] as const) {
    const word = words.find((w) => PIECES.some((p) => p[field] === w));
    if (word) found.push({ key, label: word[0].toUpperCase() + word.slice(1), test: (p) => p[field] === word, firm: false });
  }
  const used = found.filter((f) => !ignore.includes(f.key));
  const hits = (p: Piece) =>
    used.filter((f) => !f.firm && f.test(p)).length * 100 +
    words.filter((w) => `${p.name} ${p.material} ${p.colour}`.toLowerCase().includes(w)).length;
  const liked = [...reactions().values()].includes(1);
  const base = order === 'for_you' && liked ? ranked(PIECES) : spread(PIECES);
  const items = base.filter((p) => used.every((f) => !f.firm || f.test(p))).sort((a, b) => hits(b) - hits(a)).slice(0, 24);
  const named = text.startsWith('how wide') ? PIECES.find((p) => words.includes(p.name.split(' ')[0].toLowerCase())) : undefined;
  const answer = named
    ? `The ${named.name} is ${named.width_cm} cm wide.`
    : text.startsWith('how many')
      ? `There are ${PIECES.filter((p) => used.every((f) => f.test(p))).length} pieces that match.`
      : null;
  const loose = used.some((f) => !f.firm) && !items.some((p) => used.every((f) => f.test(p)));
  return {
    items: (named ? [named, ...items.filter((p) => p !== named)] : items).map(card),
    answer,
    note: loose ? 'Nothing matches all of that, so these are the closest.' : null,
    understood: used.map(({ key, label }) => ({ key, label })),
    order,
    can_personalise: liked,
  };
}

const reply = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

export async function mockFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const u = new URL(url, location.origin);
  const method = init.method ?? 'GET';
  const path = u.pathname.replace('/api/', '');
  await new Promise((ok) => setTimeout(ok, path === 'search' ? 900 : 180));
  if (method !== 'GET' && path !== 'search' && sessionStorage.getItem('mock-fail')) return reply({ message: 'Mock failure' }, 500);
  const body = typeof init.body === 'string' ? JSON.parse(init.body) : {};

  if (path === 'meta') {
    return reply({
      types: TYPES.map(([id, label]) => ({ id, label, count: PIECES.filter((p) => p.type === id).length })),
      filters: {
        materials: [...new Set(PIECES.map((p) => p.material_group))],
        colours: [...new Set(PIECES.map((p) => p.colour_group))],
        brands: BRANDS.filter(Boolean).map((name) => ({ name, count: PIECES.filter((p) => p.brand === name).length })),
        width: { min: 40, max: 240 },
      },
      counts: counts(),
    });
  }
  if (path === 'feed') {
    const q = u.searchParams;
    const feed = q.get('feed') ?? Math.random().toString(36).slice(2);
    const used = feeds.get(feed) ?? new Set<string>();
    feeds.set(feed, used);
    const match = PIECES.filter(matching(q));
    const left = ranked(spread(match)).filter((p) => !used.has(p.id));
    const items = left.slice(0, 12);
    items.forEach((p) => used.add(p.id));
    return reply({ feed, items: items.map(card), has_more: left.length > items.length });
  }
  if (path.startsWith('pieces/')) {
    const p = byId.get(path.slice(7));
    if (!p) return reply({ message: 'That piece is not in the shop.' }, 404);
    const similar = PIECES.filter((x) => x.id !== p.id && (x.type === p.type || x.colour_group === p.colour_group)).slice(0, 4);
    return reply({ piece: detail(p), similar: similar.map(card) });
  }
  if (path === 'react') {
    state.actions.push({ kind: 'react', id: body.id, value: body.value });
    persist();
    return reply({ counts: counts() });
  }
  if (path === 'undo') {
    const undone = state.actions.pop() !== undefined;
    persist();
    return reply({ undone, counts: counts() });
  }
  if (path === 'exercise') {
    const session = body.session ?? Math.random().toString(36).slice(2);
    const s = sessions.get(session) ?? { step: 0, tapped: [], shown: [] };
    sessions.set(session, s);
    s.tapped.push(...(body.tapped ?? []));
    s.step += 1;
    if (s.step > 12 || (s.step > 3 && !body.more)) {
      state.actions.push({ kind: 'grid', tapped: s.tapped });
      persist();
      return reply({ done: true, counts: counts() });
    }
    const items = spread(PIECES).filter((p) => !s.shown.includes(p.id)).slice(0, 8);
    s.shown.push(...items.map((p) => p.id));
    return reply({ session, step: s.step, items: items.map(card), can_stop: s.step >= 3, can_continue: s.step < 12, done: false });
  }
  if (path === 'search') {
    const form = init.body as FormData;
    if (!String(form.get('text') ?? '').trim() && !form.get('photo')) return reply({ message: 'Describe something or add a photo.' }, 400);
    return reply(search(form));
  }
  if (path.startsWith('explore/')) {
    const c = byId.get(path.slice(8));
    if (!c) return reply({ message: 'That piece is not in the shop.' }, 404);
    const used = new Set([c.id]);
    const seen = new Set((u.searchParams.get('seen') ?? '').split(','));
    const per = Number(u.searchParams.get('per') ?? 3);
    const r = reactions();
    const match = matching(u.searchParams);
    const take = (list: Piece[]) => {
      const out = list.filter(match).filter((p) => !used.has(p.id) && r.get(p.id) !== -1).slice(0, per);
      out.forEach((p) => used.add(p.id));
      return out.map(card);
    };
    const directions = [
      { key: 'similar', label: 'Looks similar', items: take(spread(PIECES.filter((p) => p.type === c.type))) },
      { key: 'brand', label: `More from ${c.brand}`, items: c.brand ? take(spread(PIECES.filter((p) => p.brand === c.brand))) : [] },
      { key: 'likes', label: 'Based on your likes', items: counts().liked ? take(ranked(PIECES)) : [] },
      { key: 'unseen', label: 'Not seen yet', items: take(spread(PIECES).reverse().filter((p) => !seen.has(p.id) && (u.searchParams.get('type') || p.type === c.type))) },
    ].filter((d) => d.items.length);
    return reply({ center: card(c), directions });
  }
  if (path === 'liked') {
    const r = reactions();
    const liked = [...r].filter(([, v]) => v === 1).map(([id]) => byId.get(id)!);
    const names: Record<string, string> = { wood: 'Pale and warm wood', fabric: 'Soft fabric', leather: 'Warm leather', metal: 'Dark metal', velvet: 'Deep velvet' };
    const groups: { id: string; name: string; items: Card[]; state: number }[] = [];
    const grouped = new Set<string>();
    for (const key of Object.keys(names)) {
      const items = liked.filter((p) => p.material_group === key);
      if (items.length < 2 || groups.length === 4) continue;
      items.forEach((p) => grouped.add(p.id));
      const ids = items.map((p) => p.id).join();
      const last = [...state.actions].reverse().find((a) => a.kind === 'group' && a.ids.join() === ids);
      groups.push({ id: key, name: names[key], items: items.map(card), state: last?.kind === 'group' ? last.value : 0 });
    }
    return reply({
      groups,
      others: liked.filter((p) => !grouped.has(p.id)).map(card),
      disliked: [...r].filter(([, v]) => v === -1).map(([id]) => card(byId.get(id)!)),
      can_undo: state.actions.length > 0,
    });
  }
  if (path === 'groups') {
    state.actions.push({ kind: 'group', ids: body.item_ids, value: body.value });
    persist();
    return reply({ counts: counts() });
  }
  if (path === 'saved') return reply({ items: state.saved.map((id) => detail(byId.get(id)!)) });
  if (path.startsWith('saved/')) {
    const id = path.slice(6);
    state.saved = state.saved.filter((x) => x !== id);
    if (method === 'PUT') state.saved.push(id);
    persist();
    return reply({ counts: counts() });
  }
  if (path === 'reset') {
    state.actions = [];
    state.saved = [];
    persist();
    return reply({ counts: counts() });
  }
  if (path === 'lab') {
    if ((init.headers as Record<string, string>)?.['X-Lab-Key'] !== 'mock') return reply({ message: 'Not found' }, 404);
    const a = ranked(PIECES).slice(0, 12);
    const b = [...a.slice(0, 8), ...ranked(PIECES).slice(14, 18)];
    return reply({ answers: state.actions.length, gp: a.map(card), average: b.map(card) });
  }
  return reply({ message: 'Not found' }, 404);
}
