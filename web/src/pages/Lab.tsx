// The author's panel: two models ranking the same answers. Not linked from the shop.
import { useEffect, useState, type FormEvent } from 'react';
import { api, ApiError } from '../api/client';
import type { Card, Lab as Data } from '../api/types';
import { Footer } from '../components/Layout';
import { useTitle } from '../util';

function Row({ title, note, cards, other }: { title: string; note: string; cards: Card[]; other: Card[] }) {
  const there = new Set(other.map((c) => c.id));
  return (
    <section>
      <h2>{title}</h2>
      <p className="muted">{note}</p>
      <div className="lab-row">
        {cards.map((c) => {
          const only = !there.has(c.id);
          return (
            <div key={c.id} className={only ? 'tile lab-tile only' : 'tile lab-tile'} title={c.name}>
              <img className="photo" src={c.img} alt={only ? `${c.name}, only in this row` : c.name} />
            </div>
          );
        })}
      </div>
    </section>
  );
}

export default function Lab() {
  const [key, setKey] = useState(() => sessionStorage.getItem('lab-key') ?? '');
  const [draft, setDraft] = useState('');
  const [data, setData] = useState<Data | null>(null);
  const [problem, setProblem] = useState('');
  useTitle('Lab');

  useEffect(() => {
    if (!key) return;
    let live = true;
    setProblem('');
    api.lab(key).then(
      (d) => {
        if (!live) return;
        sessionStorage.setItem('lab-key', key);
        setData(d);
      },
      (e: ApiError) => {
        if (!live) return;
        if (e.status === 404) {
          sessionStorage.removeItem('lab-key');
          setKey('');
          setProblem('That key did not work.');
        } else setProblem(e.message);
      },
    );
    return () => {
      live = false;
    };
  }, [key]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setKey(draft.trim());
  };

  return (
    <div className="app">
      <main className="page lab">
        <div>
          <h1>{data ? `Same ${data.answers} ${data.answers === 1 ? 'answer' : 'answers'}, two models` : 'Two models'}</h1>
          <p className="muted">
            <strong>An illustration, not evidence.</strong> Outlined pieces appear in only one row.
          </p>
        </div>
        {!data && (
          <form className="row" onSubmit={submit}>
            <label htmlFor="key">Key</label>
            <input id="key" className="field" type="password" autoComplete="off" value={draft} onChange={(e) => setDraft(e.target.value)} />
            <button className="btn dark">Open</button>
          </form>
        )}
        {problem && <p role="alert">{problem}</p>}
        {data && data.answers === 0 && <p>No answers yet. Like a few pieces in the shop, then come back.</p>}
        {data && data.answers > 0 && (
          <>
            <Row title="Pairwise Gaussian process" note="Can hold separate tastes" cards={data.gp} other={data.average} />
            <Row title="Averaged taste vector" note="One direction for everything" cards={data.average} other={data.gp} />
          </>
        )}
      </main>
      <Footer />
    </div>
  );
}
