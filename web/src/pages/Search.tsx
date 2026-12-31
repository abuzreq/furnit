import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate, useNavigationType, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import type { Detail, Order, SearchResult } from '../api/types';
import { Empty, Failed } from '../components/Empty';
import { Close } from '../components/Icons';
import { PhotoButton } from '../components/Layout';
import { Grid, SkeletonGrid } from '../components/PieceCard';
import { searchCache } from '../state/cache';
import { useStore } from '../state/store';
import { capital, useTitle } from '../util';

const EXAMPLES = ['blue velvet sofa under 200 cm', 'How wide is the Andrews sofa?', 'something calm and sculptural'];
const ORDERS: [Order, string][] = [
  ['for_you', 'You may like first'],
  ['match', 'Best match'],
];

type Shown = { q: string; data: SearchResult };
type State = { key: string; q: string; data?: SearchResult; error?: ApiError; last?: Shown };

export default function Search() {
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const action = useNavigationType();
  const { ingest } = useStore();
  const pieceId = location.state?.photo ? '' : params.get('piece') ?? '';
  const [chosen, setChosen] = useState<Detail | null>(null);
  const q = (params.get('q') ?? '').trim();
  // Next to a chosen piece the closest look comes first; otherwise what you may like does.
  const usual: Order = pieceId ? 'match' : 'for_you';
  const asked = params.get('order');
  const order: Order = asked === 'match' || asked === 'for_you' ? asked : usual;
  const ignore = (params.get('ignore') ?? '').split(',').filter(Boolean);
  const photo: File | null = location.state?.photo ?? null;
  const [draft, setDraft] = useState(q);
  const [preview, setPreview] = useState('');
  const [result, setResult] = useState<State>({ key: '', q: '' });
  const [attempt, setAttempt] = useState(0);
  const title = useRef<HTMLHeadingElement>(null);
  useTitle('Search');

  useEffect(() => setDraft(q), [q, location.key]);

  useEffect(() => {
    setChosen(null);
    if (!pieceId) return;
    let live = true;
    api.piece(pieceId).then((d) => live && setChosen(d.piece), () => {});
    return () => {
      live = false;
    };
  }, [pieceId]);

  useEffect(() => {
    if (!photo) return setPreview('');
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  useEffect(() => {
    if (!q && !photo && !pieceId) return;
    const key = location.key;
    // The last answer is remembered while the next is on its way, so the labels do not blink.
    const show = (next: Omit<State, 'last'>) =>
      setResult((old) => ({ ...next, last: old.data ? { q: old.q, data: old.data } : old.last }));
    const cached = action === 'POP' && attempt === 0 ? searchCache.get(key) : undefined;
    if (cached) return show({ key, q, data: cached });
    let live = true;
    show({ key, q });
    api.search(q, photo, order, ignore, pieceId).then(
      (data) => {
        searchCache.set(key, data);
        if (!live) return;
        ingest(data.items);
        show({ key, q, data });
      },
      (error: ApiError) => live && show({ key, q, error }),
    );
    return () => {
      live = false;
    };
  }, [location.key, attempt]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text && !photo && !pieceId) return;
    // A new search forgets the removed labels but keeps the chosen order.
    const next = new URLSearchParams();
    if (text) next.set('q', text);
    if (pieceId) next.set('piece', pieceId);
    if (order !== usual) next.set('order', order);
    navigate(`/search?${next}`, { state: { photo } });
  };

  /** The same search with one thing changed. */
  const change = (key: string, value: string, keepPhoto = true) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    navigate(`/search?${next}`, { state: { photo: keepPhoto ? photo : null, keepScroll: true } });
  };

  if (!q && !photo && !pieceId) {
    return (
      <main className="page">
        <Empty
          title="Search by words, a photo, or both"
          actions={
            <>
              <ul className="examples" aria-label="Example searches">
                {EXAMPLES.map((text) => (
                  <li key={text}>
                    <button type="button" className="pill" onClick={() => navigate(`/search?q=${encodeURIComponent(text)}`)}>{text}</button>
                  </li>
                ))}
              </ul>
              <PhotoButton className="btn dark" />
            </>
          }
        >
          Name what you need, ask about a piece, or describe a look. You can also drop or paste a photo anywhere on this page.
        </Empty>
      </main>
    );
  }

  const current = result.key === location.key ? result : undefined;
  const data = current?.data;
  const held = data ?? (result.data && result.q === q ? result.data : result.last?.q === q ? result.last.data : undefined);
  const labels = current?.error ? [] : (held?.understood.filter((u) => !ignore.includes(u.key)) ?? []);
  const sortable = !current?.error && !!held?.can_personalise;
  const answer = data?.answer ?? '';
  const note = data?.note ?? '';
  const heading = pieceId ? (q ? capital(q) : 'Looks that go together') : photo ? (q ? `Like your photo, ${q}` : 'Like your photo') : capital(q);

  return (
    <main className="page search">
      <div className="search-head">
        {photo && (
          <div className="preview">
            {preview && <img src={preview} alt="The photo you are searching with" />}
            <button type="button" className="icon-btn on-photo" aria-label="Remove photo" onClick={() => change('q', q, false)}>
              <Close />
            </button>
          </div>
        )}
        {pieceId && (
          <div className="preview">
            {chosen && (
              <Link to={`/piece/${encodeURIComponent(chosen.id)}`} aria-label={`Back to ${chosen.name}`}>
                <img src={chosen.img} alt={chosen.name} />
              </Link>
            )}
            <button type="button" className="icon-btn on-photo" aria-label="Search without this piece" onClick={() => change('piece', '')}>
              <Close />
            </button>
          </div>
        )}
        <div className="search-form">
          <h1 ref={title} tabIndex={-1}>{heading}</h1>
          <label htmlFor="add" className="muted">
            {pieceId ? `To go with ${chosen?.name ?? 'your piece'}. Say what you need, such as a low walnut table` : photo ? 'Add words to narrow it down, or drop in another photo' : 'Change the words, or drop in a photo'}
          </label>
          <form className="row" onSubmit={submit}>
            <input id="add" className="field" type="text" value={draft} onChange={(e) => setDraft(e.target.value)} />
            <button type="submit" className="btn dark">Search</button>
          </form>
          {labels.length > 0 && (
            <ul className="understood" aria-label="What we understood">
              {labels.map((u) => (
                <li key={u.key}>
                  <button
                    type="button"
                    className="pill"
                    aria-label={`Remove ${u.label}`}
                    onClick={() => {
                      title.current?.focus({ preventScroll: true });
                      change('ignore', [...ignore, u.key].join(','));
                    }}
                  >
                    {u.label}
                    <Close size={16} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
      {/* Always present, so that screen readers hear the answer when it arrives. */}
      <div className={answer || note || sortable ? 'results-head' : 'sr-only'}>
        <p role="status" className={answer ? 'answer' : 'sr-only'}>{answer}</p>
        {note && <p className="muted">{note}</p>}
        {sortable && (
          <div className="row end tight order" role="group" aria-label="Order">
            {ORDERS.map(([value, label]) => (
              <button
                key={value}
                type="button"
                className={order === value ? 'pill set' : 'pill'}
                aria-pressed={order === value}
                onClick={() => order !== value && change('order', value === usual ? '' : value)}
              >
                {label}
              </button>
            ))}
          </div>
        )}
      </div>
      {current?.error ? (
        current.error.status === 400 ? (
          <Empty title="We could not search with that" actions={<PhotoButton className="btn" label="Choose a photo" />}>
            {current.error.message}
          </Empty>
        ) : (
          <Failed message={current.error.message} retry={() => setAttempt((n) => n + 1)} />
        )
      ) : !data ? (
        <>
          <p className="muted" role="status">Looking for matches…</p>
          <SkeletonGrid />
        </>
      ) : data.items.length === 0 ? (
        <Empty title="No matches">{labels.length ? 'Try removing a label above, or use different words.' : 'Try fewer or different words.'}</Empty>
      ) : (
        <Grid cards={data.items} />
      )}
    </main>
  );
}
