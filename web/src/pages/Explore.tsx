import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import type { Card, Explore as Data } from '../api/types';
import { Empty, Failed } from '../components/Empty';
import { filterQuery, PieceFilters } from '../components/Filters';
import { LikeDislike, SaveIcon } from '../components/ReactionButtons';
import { useStore } from '../state/store';
import { summary, useMedia, useTitle } from '../util';

// Each history entry keeps its view, so Back shows exactly what was there before.
const views = {
  get: (key: string, id: string, query: string): Data | null => {
    const data: Data | null = JSON.parse(sessionStorage.getItem(`explore:${key}:${query}`) ?? 'null');
    return data?.center.id === id ? data : null;
  },
  set: (key: string, query: string, data: Data) => {
    try {
      sessionStorage.setItem(`explore:${key}:${query}`, JSON.stringify(data));
    } catch {
      /* storage full or blocked: Back will ask the server again */
    }
  },
};

/** Where one cluster of up to three pieces and its label sit. x is measured from the middle. */
type Slot = { label: { x: number; y: number; align: 'left' | 'right' | 'center' }; items: { x: number; y: number; size: number }[] };

const mirror = (s: Slot, side: 1 | -1): Slot => ({
  label: { ...s.label, x: s.label.x * side, align: side < 0 ? 'left' : 'right' },
  items: s.items.map((i) => ({ ...i, x: i.x * side })),
});

// Desktop measurements, taken from the approved design (1160 by 740, centre at 350).
const corner = (bottom: boolean): Slot => ({
  label: { x: 560, y: bottom ? 540 : 160, align: 'right' },
  items: [
    { x: 292, y: bottom ? 502 : 198, size: 136 },
    { x: 438, y: bottom ? 458 : 242, size: 104 },
    { x: 368, y: bottom ? 612 : 88, size: 84 },
  ],
});
const middle: Slot = {
  label: { x: 560, y: 180, align: 'right' },
  items: [
    { x: 310, y: 350, size: 136 },
    { x: 440, y: 270, size: 104 },
    { x: 420, y: 462, size: 84 },
  ],
};
// Fewer than four directions are placed so that the whole still looks balanced.
const WIDE: Slot[][] = [
  [],
  [mirror(middle, 1)],
  [mirror(middle, -1), mirror(middle, 1)],
  [mirror(corner(false), -1), mirror(middle, 1), mirror(corner(true), -1)],
  [mirror(corner(false), -1), mirror(corner(false), 1), mirror(corner(true), -1), mirror(corner(true), 1)],
];

// Phone measurements (390 by 844, centre at 400), two pieces per direction.
const phone = (side: 1 | -1, bottom: boolean): Slot => ({
  label: { x: side * 175, y: bottom ? 692 : 108, align: side < 0 ? 'left' : 'right' },
  items: [
    { x: side * 122, y: bottom ? 550 : 250, size: 88 },
    { x: side * 146, y: bottom ? 640 : 160, size: 60 },
  ],
});
const phoneMid = (bottom: boolean): Slot => ({
  label: { x: 0, y: bottom ? 678 : 108, align: 'center' },
  items: [
    { x: -40, y: bottom ? 590 : 200, size: 88 },
    { x: 52, y: bottom ? 610 : 180, size: 60 },
  ],
});
const PHONE: Slot[][] = [
  [],
  [phoneMid(true)],
  [phoneMid(false), phoneMid(true)],
  [phone(-1, false), phone(1, false), phoneMid(true)],
  [phone(-1, false), phone(1, false), phone(-1, true), phone(1, true)],
];

const MOVE_MS = 320;

function useWidth() {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const measure = () => setWidth(el.clientWidth);
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(el);
    return () => watch.disconnect();
  }, []);
  return [ref, width] as const;
}

type StageProps = {
  data: Data;
  onPick: (card: Card) => void;
  narrow: boolean;
  /** Set when filters are on, to offer a way out if nothing around the centre matches them. */
  onClear: (() => void) | null;
};

function Stage({ data, onPick, narrow, onClear }: StageProps) {
  const [ref, width] = useWidth();
  const [moving, setMoving] = useState<string | null>(null);
  const still = useMedia('(prefers-reduced-motion: reduce)');
  const { reactionOf } = useStore();
  const { center, directions } = data;

  const layout = (narrow ? PHONE : WIDE)[Math.min(directions.length, 4)];
  // Narrow screens squeeze sideways positions; middling screens shrink the whole drawing.
  const sx = narrow ? Math.min(1.15, width / 390) : Math.min(1, width / 1160);
  const k = narrow ? Math.min(1, sx) : Math.max(0.66, sx);
  const sy = narrow ? 1 : k;
  const cy = (narrow ? 400 : 350) * sy;
  const big = (narrow ? 196 : 340) * k;
  const caption = (narrow ? 724 : 540) * sy;

  const at = (x: number, y: number, size: number) => ({
    left: width / 2 + x * sx - (size * k) / 2,
    top: y * sy - (size * k) / 2,
    width: size * k,
    height: size * k,
    padding: size * k * 0.16,
  });
  const middleSpot = { left: width / 2 - big / 2, top: cy - big / 2, width: big, height: big, padding: big * 0.14 };

  const pick = (card: Card) => {
    if (moving) return;
    if (still) return onPick(card);
    setMoving(card.id);
    window.setTimeout(() => onPick(card), MOVE_MS);
  };

  return (
    <div ref={ref} className={moving ? 'stage moving' : 'stage'} style={{ height: caption + 130 }}>
      {width > 0 && (
        <>
          <div aria-hidden="true" className="orbit" style={{ top: cy, width: narrow ? 330 * sx : 940 * sx, height: narrow ? 470 : 560 * sy }} />
          <div className={reactionOf(center) === -1 ? 'centre faded' : 'centre'} style={middleSpot}>
            <img className="photo" src={center.img_large} alt={center.name} />
          </div>
          {directions.slice(0, 4).map((d, n) => {
            const slot = layout[n];
            const labelX = width / 2 + slot.label.x * sx;
            return (
              <section key={d.key} aria-label={d.label}>
                <h2
                  className="direction"
                  style={{
                    top: slot.label.y * sy,
                    ...(slot.label.align === 'left'
                      ? { left: Math.max(8, labelX) }
                      : slot.label.align === 'right'
                        ? { right: Math.max(8, width - labelX), textAlign: 'right' }
                        : { left: width / 2, transform: 'translate(-50%, -50%)', textAlign: 'center' }),
                  }}
                >
                  {d.label}
                </h2>
                {d.items.slice(0, slot.items.length).map((c, j) => {
                  const s = slot.items[j];
                  return (
                    <button
                      key={c.id}
                      type="button"
                      className={['satellite', moving === c.id ? 'chosen' : '', reactionOf(c) === -1 ? 'faded' : ''].join(' ')}
                      style={moving === c.id ? middleSpot : at(s.x, s.y, s.size)}
                      aria-label={`${d.label}: ${c.name}${c.brand ? `, ${c.brand}` : ''}`}
                      title={c.name}
                      onClick={() => pick(c)}
                    >
                      <img className="photo" src={c.img} alt="" />
                    </button>
                  );
                })}
              </section>
            );
          })}
          {onClear && directions.length === 0 && (
            <div className="no-matches" role="status" style={{ top: narrow ? 70 : 68 }}>
              <span>No other pieces match those choices.</span>
              <button type="button" className="pill" onClick={onClear}>Clear filters</button>
            </div>
          )}
          <div className="caption" style={{ top: caption }}>
            <div>
              <h1 tabIndex={-1} id="centre-name">{center.name}</h1>
              <div className="muted">{summary(center)}</div>
            </div>
            <div className="row center tight">
              <LikeDislike card={center} />
              <SaveIcon card={center} />
              <Link to={`/piece/${encodeURIComponent(center.id)}`} className="btn dark small">View piece</Link>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default function Explore() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const narrow = useMedia('(max-width: 759px)');
  const { ingest } = useStore();
  const depth: number = location.state?.depth ?? 0;
  const query = filterQuery(params);
  const search = query ? `?${query}` : '';
  const [view, setView] = useState<{ id: string; query: string; data: Data } | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [nothing, setNothing] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const shownId = useRef('');
  useTitle('Explore');

  useEffect(() => {
    let live = true;
    setError(null);
    setNothing(false);
    const fail = (e: ApiError) => live && setError(e);
    if (!id) {
      api.feed(new URLSearchParams(query)).then(({ items }) => {
        if (!live) return;
        if (!items.length) return setNothing(true);
        navigate(`/explore/${encodeURIComponent(items[0].id)}${search}`, { replace: true });
      }, fail);
    } else {
      const show = (data: Data) => {
        setView({ id, query, data });
        // Move focus to a new centre piece, but leave it on the filters when only they changed.
        if (depth > 0 && shownId.current !== id) requestAnimationFrame(() => document.getElementById('centre-name')?.focus({ preventScroll: true }));
        shownId.current = id;
      };
      const kept = views.get(location.key, id, query);
      if (kept) show(kept);
      else {
        api.explore(id, location.state?.seen ?? [], query).then((data) => {
          views.set(location.key, query, data);
          if (!live) return;
          ingest([data.center, ...data.directions.flatMap((d) => d.items)]);
          show(data);
        }, fail);
      }
    }
    return () => {
      live = false;
    };
  }, [id, location.key, attempt]);

  const pick = (card: Card) => {
    const shown = view ? [view.data.center, ...view.data.directions.flatMap((d) => d.items.slice(0, narrow ? 2 : 3))] : [];
    const seen = [...new Set([...(location.state?.seen ?? []), ...shown.map((c) => c.id)])].slice(-200);
    navigate(`/explore/${encodeURIComponent(card.id)}${search}`, { state: { depth: depth + 1, seen } });
  };

  // A change of filters is a new history entry with the same centre piece and the same number of steps.
  const filter = (next: string) =>
    navigate(`${location.pathname}${next ? `?${next}` : ''}`, { state: { ...location.state, keepScroll: true } });
  const setFilter = (key: string, value: string) => {
    const next = new URLSearchParams(query);
    if (value) next.set(key, value);
    else next.delete(key);
    filter(next.toString());
  };
  const clear = () => filter('');

  // While the next view is on its way, the previous one stays with the chosen piece in the middle.
  const ready = view && view.id === id && view.query === query;
  const alone = !!ready && !!query && view.data.directions.length === 0;

  return (
    <main className="explore-page">
      {narrow && <Link to="/" className="explore-shop">Shop</Link>}
      <div className="filter-bar">
        <div className="filters" role="group" aria-label="Filters">
          <PieceFilters params={params} onPick={setFilter} withType />
          {query && (
            <button type="button" className="text-btn" onClick={clear}>Clear filters</button>
          )}
        </div>
      </div>
      <div className="explore">
        <div className="explore-hint muted">
          {depth > 0 && (
            <button type="button" className="pill" onClick={() => navigate(-1)}>Back</button>
          )}
          {!alone && !nothing && !error && <span>{depth === 0 ? 'Pick any piece to keep going' : `${depth} ${depth === 1 ? 'step' : 'steps'} from where you began`}</span>}
        </div>
        {error ? (
          error.status === 404 ? (
            <Empty title="That piece is not in the shop" actions={<Link to={`/explore${search}`} className="btn dark">Explore from another</Link>} />
          ) : (
            <Failed message={error.message} retry={() => setAttempt((n) => n + 1)} />
          )
        ) : nothing ? (
          query ? (
            <Empty title="Nothing matches those choices" actions={<button type="button" className="btn" onClick={clear}>Clear filters</button>}>
              Try removing a filter.
            </Empty>
          ) : (
            <Empty title="Nothing to explore yet" actions={<Link to="/" className="btn">Back to the shop</Link>} />
          )
        ) : view ? (
          <div aria-busy={!ready}>
            <Stage key={view.id} data={view.data} onPick={pick} narrow={narrow} onClear={view.query ? clear : null} />
          </div>
        ) : (
          <div className="explore-loading" role="status" aria-label="Loading"><div className="skeleton" /></div>
        )}
      </div>
    </main>
  );
}
