import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigationType, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { Empty, Failed } from '../components/Empty';
import { FILTER_KEYS, filterQuery, PieceFilters } from '../components/Filters';
import { Grid, SkeletonGrid } from '../components/PieceCard';
import { feedCache, type FeedView } from '../state/cache';
import { useStore } from '../state/store';
import { useChosen } from '../state/useChosen';
import { useTitle } from '../util';

const PAGE = 12;

function Invitation() {
  return (
    <div className="callout">
      <div>
        <h2>Not sure where to start?</h2>
        <p className="muted">Pick a few pieces so we can recommend more.</p>
      </div>
      <Link to="/start" className="btn dark">Pick a few</Link>
    </div>
  );
}

function Feed({ query, invite }: { query: string; invite: boolean }) {
  const location = useLocation();
  const action = useNavigationType();
  const { ingest, tasteVersion } = useStore();
  const [view, setView] = useState<FeedView>(() => (action === 'POP' && feedCache.get(location.key)) || { items: [], feed: null, hasMore: true });
  const [error, setError] = useState<ApiError | null>(null);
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

  // A fresh observer per page: it reports where the end is now, not where it was before the page grew.
  useEffect(() => {
    const el = sentinel.current;
    if (!el || error || !view.items.length || !view.hasMore) return;
    const watch = new IntersectionObserver(([e]) => e.isIntersecting && more(), { rootMargin: '0px 0px 200px 0px' });
    watch.observe(el);
    return () => watch.disconnect();
  }, [view, error, more]);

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
      {invite && (view.items.length > 0 || empty) && <Invitation />}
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
  const { meta, counts } = useStore();
  const type = params.get('type');
  useTitle(meta?.types.find((t) => t.id === type)?.label ?? '');

  const pieceId = params.get('piece') ?? '';
  const chosen = useChosen(pieceId);
  const filters = filterQuery(params);
  const query = pieceId ? `${filters}&piece=${encodeURIComponent(pieceId)}` : filters;
  const pick = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: false, state: { keepScroll: true } });
  };
  const filtered = FILTER_KEYS.some((k) => k !== 'type' && params.get(k));

  // New visitors are invited first. Decided once per visit to the page, so nothing jumps at the first like.
  const isNew = useRef<boolean | null>(null);
  if (isNew.current === null && meta) isNew.current = counts.liked === 0;
  const inviteFirst = isNew.current === true && !pieceId && !type && !filtered;

  return (
    <main className="page shop">
      {inviteFirst && <Invitation />}
      {pieceId ? (
        <div>
          <h1 className="matching">{chosen ? `To go with ${chosen.name}` : 'Pieces that go together'}</h1>
          <p className="muted">Closest in look first. Choose a category or filter for what you need.</p>
        </div>
      ) : (
        <h1 className="sr-only">Shop</h1>
      )}
      <div className="filters">
        <PieceFilters params={params} onPick={pick} />
        {filtered && (
          <Link to={`/?${new URLSearchParams({ ...(type && { type }), ...(pieceId && { piece: pieceId }) })}`} state={{ keepScroll: true }} className="text-btn">
            Clear filters
          </Link>
        )}
      </div>
      <Feed key={location.key} query={query} invite={!pieceId && !inviteFirst && !!meta} />
    </main>
  );
}
