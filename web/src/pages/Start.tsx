import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import type { Card } from '../api/types';
import { Failed } from '../components/Empty';
import { Tick } from '../components/Icons';
import { clearFeedCache } from '../state/cache';
import { useStore } from '../state/store';
import { useTitle } from '../util';

type Screen = { session: string; step: number; items: Card[] };

export default function Start() {
  const [screen, setScreen] = useState<Screen | null>(null);
  const [tapped, setTapped] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const { setCounts, tasteChanged } = useStore();
  const navigate = useNavigate();
  const last = useRef<{ session?: string; tapped?: string[] }>({});
  const started = useRef(false);
  const alive = useRef(true);
  const title = useRef<HTMLHeadingElement>(null);
  useTitle('Pick a few');

  const send = async (body: { session?: string; tapped?: string[] }) => {
    last.current = body;
    setBusy(true);
    setError(null);
    try {
      const res = await api.exercise(body);
      if (res.done) {
        setCounts(res.counts);
        tasteChanged();
        clearFeedCache();
        if (alive.current) navigate('/');
        return;
      }
      setScreen(res);
      setTapped([]);
      window.scrollTo(0, 0);
      if (res.step > 1) title.current?.focus({ preventScroll: true });
    } catch (e) {
      setError(e as ApiError);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    alive.current = true;
    if (!started.current) {
      started.current = true;
      send({});
    }
    return () => {
      alive.current = false;
    };
  }, []);

  const toggle = (id: string) => setTapped((t) => (t.includes(id) ? t.filter((x) => x !== id) : [...t, id]));

  return (
    <main className="page start">
      <div className="start-head">
        <div>
          <h1 ref={title} tabIndex={-1}>Tap anything you’d live with</h1>
          <p className="lead muted">As many as you like, or none at all.</p>
        </div>
        {screen && (
          <div className="progress" role="img" aria-label={`Screen ${screen.step} of 3`}>
            {[1, 2, 3].map((n) => (
              <span key={n} className={n <= screen.step ? 'on' : ''} />
            ))}
          </div>
        )}
      </div>
      {error && <Failed message={error.message} retry={() => send(error.status === 400 ? {} : last.current)} />}
      <div className={busy ? 'picks busy' : 'picks'} aria-busy={busy}>
        {screen
          ? screen.items.map((c) => {
              const on = tapped.includes(c.id);
              return (
                <button key={c.id} type="button" className="tile pick" aria-pressed={on} aria-label={c.name} onClick={() => toggle(c.id)}>
                  <img className="photo" src={c.img} alt={c.name} />
                  {on && <span className="badge"><Tick /></span>}
                </button>
              );
            })
          : !error && Array.from({ length: 8 }, (_, i) => <div key={i} className="tile pick skeleton" />)}
      </div>
      <div className="start-foot">
        <Link to="/" className="quiet-link">Back to the shop</Link>
        <button type="button" className="btn dark" disabled={busy || !screen} onClick={() => screen && send({ session: screen.session, tapped })}>
          Next
        </button>
      </div>
    </main>
  );
}
