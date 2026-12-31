import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import type { Detail } from '../api/types';
import { Empty, Failed } from '../components/Empty';
import { Close } from '../components/Icons';
import { LikeDislike } from '../components/ReactionButtons';
import { useStore } from '../state/store';
import { useData } from '../state/useData';
import { cm, listed, TYPE_ONE, useTitle } from '../util';

const ROWS: [string, (p: Detail) => string][] = [
  ['Type', (p) => TYPE_ONE[p.type] ?? listed(p.type)],
  ['Material', (p) => listed(p.material)],
  ['Colour', (p) => listed(p.colour)],
  ['Width', (p) => cm(p.width_cm)],
  ['Depth', (p) => cm(p.depth_cm)],
  ['Height', (p) => cm(p.height_cm)],
];

export default function Saved() {
  const { ingest, savedOf, setSaved } = useStore();
  const { data, error, reload } = useData('saved', api.saved, (d) => ingest(d.items));
  // null means the visitor has not chosen yet: compare the first three.
  const [picked, setPicked] = useState<string[] | null>(() => JSON.parse(sessionStorage.getItem('compare') ?? 'null'));
  useTitle('Saved');

  const items = data?.items.filter(savedOf) ?? [];
  const chosen = (picked ?? items.slice(0, 3).map((p) => p.id)).filter((id) => items.some((p) => p.id === id));
  const compared = chosen.map((id) => items.find((p) => p.id === id)!);

  const choose = (ids: string[]) => {
    setPicked(ids);
    sessionStorage.setItem('compare', JSON.stringify(ids));
  };
  const toggle = (id: string) => choose(chosen.includes(id) ? chosen.filter((x) => x !== id) : [...chosen, id].slice(-3));
  const remove = async (p: Detail) => {
    choose(chosen.filter((x) => x !== p.id));
    await setSaved(p, false);
  };
  const columns = [compared[0], compared[1], compared[2]];

  return (
    <main className="page saved">
      <div className="title-row">
        <div>
          <h1>Saved</h1>
          <p className="lead muted">Your shortlist to compare and show a client.</p>
        </div>
        {compared.length > 0 && (
          <Link to={`/present?ids=${compared.map((p) => encodeURIComponent(p.id)).join(',')}`} className="btn dark">
            Present to client
          </Link>
        )}
      </div>

      {error && <Failed message={error.message} retry={reload} />}
      {!data && !error && <p className="muted" role="status">Loading…</p>}
      {data && items.length === 0 && (
        <Empty title="Nothing saved yet" actions={<Link to="/" className="btn dark">Browse the shop</Link>}>
          Tap the bookmark on a photo to keep a piece here for a client.
        </Empty>
      )}

      {items.length > 0 && (
        <>
          <div className="saved-grid">
            {items.map((p) => (
              <article key={p.id}>
                <div className={chosen.includes(p.id) ? 'tile saved-tile chosen' : 'tile saved-tile'}>
                  <Link to={`/piece/${encodeURIComponent(p.id)}`} className="card-photo">
                    <img className="photo" src={p.img} alt={p.name} loading="lazy" />
                  </Link>
                  <button type="button" className="icon-btn on-photo" aria-label={`Remove ${p.name}`} onClick={() => remove(p)}>
                    <Close />
                  </button>
                </div>
                <div className="card-text">
                  <div className="strong">{p.name}</div>
                  <div className="muted">{p.brand ?? '\u00a0'}</div>
                </div>
                <label className="check">
                  <input type="checkbox" checked={chosen.includes(p.id)} onChange={() => toggle(p.id)} />
                  Compare<span className="sr-only"> {p.name}</span>
                </label>
              </article>
            ))}
          </div>

          <section className="compare">
            <div className="compare-title">
              <h2>Side by side</h2>
              <span className="muted">Up to three pieces</span>
            </div>
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Comparison">
              <table>
                <thead>
                  <tr>
                    <td />
                    {columns.map((p, i) => (
                      <th key={p?.id ?? i} scope="col">
                        <div className="tile compare-tile">
                          {p ? <img className="photo" src={p.img_large} alt={p.name} /> : <span className="muted">Tick another piece above</span>}
                        </div>
                        {p && (
                          <>
                            <div className="compare-name">{p.name}</div>
                            <div className="muted">{p.brand}</div>
                            <div className="row tight compare-thumbs">
                              <LikeDislike card={p} />
                            </div>
                          </>
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {ROWS.map(([label, value]) => (
                    <tr key={label}>
                      <th scope="row" className="muted">{label}</th>
                      {columns.map((p, i) => (
                        <td key={p?.id ?? i}>{p ? value(p) : ''}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
