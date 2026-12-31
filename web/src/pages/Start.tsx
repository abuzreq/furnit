import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import type { Card } from '../api/types';
import { Failed } from '../components/Empty';
import { Tick } from '../components/Icons';
import { clearFeedCache } from '../state/cache';
import { useStore } from '../state/store';
import { useTitle } from '../util';

type Screen = { session: string; step: number; items: Card[]; can_stop: boolean; can_continue: boolean };
type Answer = { session?: string; tapped?: string[]; more?: boolean };

export default function Start() {
  const [screen, setScreen] = useState<Screen | null>(null);
  const [tapped, setTapped] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const { setCounts, tasteChanged } = useStore();
  const navigate = useNavigate();
  const last = useRef<Answer>({});
  const started = useRef(false);
  const alive = useRef(true);
  const title = useRef<HTMLHeadingElement>(null);
  useTitle('Pick a few');

  const send = async (body: Answer) => {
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
      if (body.session) title.current?.focus({ preventScroll: true });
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

  // the first three screens show how far along you are; after that there is no end to count down to
  const counted = screen && screen.step <= 3 && screen.can_stop === (screen.step === 3);
  const next = (more: boolean) => screen && send({ session: screen.session, tapped, more });

  return (
    <main className="page start">
      <div className="start-head">
        <div>
          <h1 ref={title} tabIndex={-1}>Tap anything you’d live with</h1>
          <p className="lead muted">As many as you like, or none at all.</p>
        </div>
        {screen && !counted && <p className="muted">Screen {screen.step}</p>}
        {screen && counted && (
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
        {screen?.can_stop ? (
          <div className="start-end">
            {screen.can_continue && <p className="muted">The more you pick, the closer our recommendations get to your taste.</p>}
            <div className="row">
              {screen.can_continue && (
                <button type="button" className="btn" disabled={busy} onClick={() => next(true)}>
                  Keep picking
                </button>
              )}
              <button type="button" className="btn dark" disabled={busy} onClick={() => next(false)}>
                See my shop
              </button>
            </div>
          </div>
        ) : (
          <button type="button" className="btn dark" disabled={busy || !screen} onClick={() => next(true)}>
            Next
          </button>
        )}
      </div>
    </main>
  );
}
