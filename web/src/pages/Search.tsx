import { useEffect, useState, type FormEvent } from 'react';
import { useLocation, useNavigate, useNavigationType, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import type { Card } from '../api/types';
import { Empty, Failed } from '../components/Empty';
import { Close } from '../components/Icons';
import { PhotoButton } from '../components/Layout';
import { Grid, SkeletonGrid } from '../components/PieceCard';
import { searchCache } from '../state/cache';
import { useStore } from '../state/store';
import { capital, useTitle } from '../util';

export default function Search() {
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const action = useNavigationType();
  const { ingest } = useStore();
  const q = (params.get('q') ?? '').trim();
  const photo: File | null = location.state?.photo ?? null;
  const [draft, setDraft] = useState(q);
  const [preview, setPreview] = useState('');
  const [result, setResult] = useState<{ key: string; items?: Card[]; error?: ApiError }>({ key: '' });
  const [attempt, setAttempt] = useState(0);
  useTitle('Search');

  useEffect(() => setDraft(q), [q, location.key]);

  useEffect(() => {
    if (!photo) return setPreview('');
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  useEffect(() => {
    if (!q && !photo) return;
    const key = location.key;
    const cached = action === 'POP' && attempt === 0 ? searchCache.get(key) : undefined;
    if (cached) return setResult({ key, items: cached });
    let live = true;
    setResult({ key });
    api.search(q, photo).then(
      ({ items }) => {
        searchCache.set(key, items);
        if (!live) return;
        ingest(items);
        setResult({ key, items });
      },
      (error: ApiError) => live && setResult({ key, error }),
    );
    return () => {
      live = false;
    };
  }, [location.key, attempt]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text && !photo) return;
    navigate(text ? `/search?q=${encodeURIComponent(text)}` : '/search', { state: { photo } });
  };

  if (!q && !photo) {
    return (
      <main className="page">
        <Empty title="Search by words, a photo, or both" actions={<PhotoButton className="btn dark" />}>
          Describe the piece in the box above, or drop or paste a photo anywhere on this page.
        </Empty>
      </main>
    );
  }

  const current = result.key === location.key ? result : { key: '' };
  const heading = photo ? (q ? `Like your photo, ${q}` : 'Like your photo') : capital(q);

  return (
    <main className="page search">
      <div className="search-head">
        {photo && (
          <div className="preview">
            {preview && <img src={preview} alt="The photo you are searching with" />}
            <button type="button" className="icon-btn on-photo" aria-label="Remove photo" onClick={() => navigate(q ? `/search?q=${encodeURIComponent(q)}` : '/search', { state: null })}>
              <Close />
            </button>
          </div>
        )}
        <div className="search-form">
          <h1>{heading}</h1>
          <label htmlFor="add" className="muted">
            {photo ? 'Add words to narrow it down, or drop in another photo' : 'Change the words, or drop in a photo'}
          </label>
          <form className="row" onSubmit={submit}>
            <input id="add" className="field" type="text" value={draft} onChange={(e) => setDraft(e.target.value)} />
            <button type="submit" className="btn dark">Search</button>
          </form>
        </div>
      </div>
      {current.error ? (
        current.error.status === 400 ? (
          <Empty title="We could not search with that" actions={<PhotoButton className="btn" label="Choose a photo" />}>
            {current.error.message}
          </Empty>
        ) : (
          <Failed message={current.error.message} retry={() => setAttempt((n) => n + 1)} />
        )
      ) : !current.items ? (
        <>
          <p className="muted" role="status">Looking for matches…</p>
          <SkeletonGrid />
        </>
      ) : current.items.length === 0 ? (
        <Empty title="No matches">Try fewer or different words.</Empty>
      ) : (
        <Grid cards={current.items} />
      )}
    </main>
  );
}
