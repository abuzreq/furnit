import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigationType, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { Empty, Failed } from '../components/Empty';
import { Chevron } from '../components/Icons';
import { Grid, SkeletonGrid } from '../components/PieceCard';
import { feedCache, type FeedView } from '../state/cache';
import { useStore } from '../state/store';
import { capital, useTitle } from '../util';

const FILTERS = ['type', 'material', 'colour', 'brand', 'width_max'] as const;
const PAGE = 12;

type Option = { value: string; label: string };

function Filter({ name, value, options, onPick }: { name: string; value: string; options: Option[]; onPick: (v: string) => void }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: PointerEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      setOpen(false);
      box.current?.querySelector('button')?.focus();
    };
    window.addEventListener('pointerdown', away);
    window.addEventListener('keydown', esc);
    return () => {
      window.removeEventListener('pointerdown', away);
      window.removeEventListener('keydown', esc);
    };
  }, [open]);
  const chosen = options.find((o) => o.value === value)?.label;
  return (
    <div className="filter" ref={box} onBlur={(e) => e.relatedTarget && !box.current?.contains(e.relatedTarget) && setOpen(false)}>
      <button type="button" className={value ? 'pill set' : 'pill'} aria-expanded={open} onClick={() => setOpen(!open)}>
        {chosen ? `${name}: ${chosen}` : name}
        <Chevron />
      </button>
      {open && (
        <ul className="menu" aria-label={name}>
          {[{ value: '', label: 'Any' }, ...options].map((o) => (
            <li key={o.value}>
              <button
                type="button"
                aria-pressed={o.value === value}
                onClick={() => {
                  onPick(o.value);
                  setOpen(false);
                  box.current?.querySelector('button')?.focus();
                }}
              >
                {o.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Feed({ query }: { query: string }) {
  const location = useLocation();
  const action = useNavigationType();
  const { ingest, tasteVersion } = useStore();
  const [view, setView] = useState<FeedView>(() => (action === 'POP' && feedCache.get(location.key)) || { items: [], feed: null, hasMore: true });
  const [error, setError] = useState<ApiError | null>(null);
  const [near, setNear] = useState(false);
  const busy = useRef(false);
  const alive = useRef(true);
  const sentinel = useRef<HTMLDivElement>(null);
  const viewRef = useRef(view);
  viewRef.current = view;

  const more = useCallback(async () => {
    if (busy.current || !viewRef.current.hasMore) return;
    busy.current = true;
    setError(null);
    try {
      let feed = viewRef.current.feed;
      for (;;) {
        const version = tasteVersion();
        const params = new URLSearchParams(query);
        if (feed) params.set('feed', feed);
        const page = await api.feed(params);
        if (!alive.current) return;
        feed = page.feed;
        // A like arrived while this page was on its way: drop it and ask again.
        if (version !== tasteVersion() && page.has_more) continue;
        ingest(page.items);
        const old = viewRef.current;
        const have = new Set(old.items.map((c) => c.id));
        const next = {
          feed: page.feed,
          items: [...old.items, ...page.items.filter((c) => !have.has(c.id))],
          hasMore: page.has_more && page.items.length > 0,
        };
        viewRef.current = next;
        feedCache.set(location.key, next);
        setView(next);
        break;
      }
    } catch (e) {
      if (alive.current) setError(e as ApiError);
    } finally {
      busy.current = false;
    }
  }, [query, location.key, ingest, tasteVersion]);

  useEffect(() => {
    alive.current = true;
    if (!viewRef.current.items.length) more();
    return () => {
      alive.current = false;
    };
  }, [more]);

  useLayoutEffect(() => {
    const el = sentinel.current;
    if (!el) return;
    const watch = new IntersectionObserver(([e]) => setNear(e.isIntersecting), { rootMargin: '0px 0px 200px 0px' });
    watch.observe(el);
    return () => watch.disconnect();
  }, []);

  useEffect(() => {
    if (near && !error && view.items.length) more();
  }, [near, error, view, more]);

  const empty = !view.items.length && !view.hasMore;
  return (
    <>
      {empty && (
        <Empty title="Nothing matches those choices" actions={<Link to="/" className="btn">Clear and see everything</Link>}>
          Try removing a filter.
        </Empty>
      )}
      {view.items.length > 0 && <Grid cards={view.items.slice(0, PAGE)} />}
      {!view.items.length && view.hasMore && !error && <SkeletonGrid count={PAGE} />}
      {(view.items.length > 0 || empty) && (
        <div className="callout">
          <div>
            <h2>Not sure where to start?</h2>
            <p className="muted">Pick a few pieces so we can recommend more.</p>
          </div>
          <Link to="/start" className="btn dark">Pick a few</Link>
        </div>
      )}
      {view.items.length > PAGE && <Grid cards={view.items.slice(PAGE)} />}
      {error && <Failed message={error.message} retry={more} />}
      <div ref={sentinel} className="sentinel" role="status">
        {view.items.length > 0 && view.hasMore && !error ? <span className="muted">Loading more pieces…</span> : null}
      </div>
    </>
  );
}

export default function Shop() {
  const [params, setParams] = useSearchParams();
  const location = useLocation();
  const { meta } = useStore();
  const type = params.get('type');
  useTitle(meta?.types.find((t) => t.id === type)?.label ?? '');

  const query = new URLSearchParams(FILTERS.flatMap((k) => (params.get(k) ? [[k, params.get(k)!]] : []))).toString();
  const pick = (key: string) => (value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: false, state: { keepScroll: true } });
  };
  const widths = meta
    ? [60, 90, 120, 160, 200, 250].filter((w) => w > meta.filters.width.min && w < meta.filters.width.max)
    : [];
  const words = (list: string[]) => list.map((v) => ({ value: v, label: capital(v) }));
  const filtered = FILTERS.some((k) => k !== 'type' && params.get(k));

  return (
    <main className="page shop">
      <h1 className="sr-only">Shop</h1>
      <div className="filters">
        <Filter name="Material" value={params.get('material') ?? ''} options={words(meta?.filters.materials ?? [])} onPick={pick('material')} />
        <Filter name="Colour" value={params.get('colour') ?? ''} options={words(meta?.filters.colours ?? [])} onPick={pick('colour')} />
        <Filter name="Width" value={params.get('width_max') ?? ''} options={widths.map((w) => ({ value: String(w), label: `Up to ${w} cm` }))} onPick={pick('width_max')} />
        <Filter
          name="Brand"
          value={params.get('brand') ?? ''}
          options={(meta?.filters.brands ?? []).map((b) => ({ value: b.name, label: b.name }))}
          onPick={pick('brand')}
        />
        {filtered && (
          <Link to={type ? `/?type=${type}` : '/'} state={{ keepScroll: true }} className="text-btn">
            Clear filters
          </Link>
        )}
      </div>
      <Feed key={location.key} query={query} />
    </main>
  );
}
