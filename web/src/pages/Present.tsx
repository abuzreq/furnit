import { useLayoutEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../api/client';
import type { Detail } from '../api/types';
import { Empty, Failed } from '../components/Empty';
import { Footer } from '../components/Layout';
import { useData } from '../state/useData';
import { useTitle } from '../util';

const NUMBER = ['', 'One', 'Two', 'Three'];
const MANY: Record<string, [string, string]> = {
  chairs: ['chair', 'chairs'], sofas: ['sofa', 'sofas'], tables: ['table', 'tables'], beds: ['bed', 'beds'], desks: ['desk', 'desks'],
};

function defaultTitle(pieces: Detail[]) {
  const same = pieces.every((p) => p.type === pieces[0].type);
  const [one, many] = (same && MANY[pieces[0].type]) || ['piece', 'pieces'];
  return `${NUMBER[pieces.length]} ${pieces.length === 1 ? one : many} to consider`;
}

const size = (p: Detail) => {
  const parts = [
    p.width_cm !== null && `${Math.round(p.width_cm)} cm wide`,
    p.depth_cm !== null && `${Math.round(p.depth_cm)} cm deep`,
    p.height_cm !== null && `${Math.round(p.height_cm)} cm high`,
  ].filter(Boolean);
  return parts.length === 3 ? parts.join(', ') : [...parts, parts.length ? 'other sizes not listed' : 'Size not listed'].join(', ');
};

export default function Present() {
  const [params] = useSearchParams();
  const ids = (params.get('ids') ?? '').split(',').filter(Boolean).slice(0, 3);
  const key = ids.join(',');
  const { data, error, reload } = useData(`present:${key}`, () => Promise.all(ids.map((id) => api.piece(id).then((r) => r.piece))));
  const [edited, setEdited] = useState<string | null>(() => sessionStorage.getItem(`title:${key}`));
  const title = edited ?? (data?.length ? defaultTitle(data) : '');
  useTitle(title);

  // The title box is as tall as its words.
  const box = useRef<HTMLTextAreaElement>(null);
  useLayoutEffect(() => {
    const fit = () => {
      const el = box.current;
      if (!el) return;
      el.style.height = 'auto';
      el.style.height = `${el.scrollHeight}px`;
    };
    fit();
    document.fonts.ready.then(fit);
    window.addEventListener('resize', fit);
    return () => window.removeEventListener('resize', fit);
  }, [title]);

  return (
    <div className="app">
      <main className="page present">
        <div className="present-head">
          {data && data.length > 0 ? (
            <h1>
              <textarea
                ref={box}
                rows={1}
                aria-label="Title"
                value={title}
                maxLength={90}
                onChange={(e) => {
                  const value = e.target.value.replace(/\n/g, ' ');
                  setEdited(value);
                  sessionStorage.setItem(`title:${key}`, value);
                }}
              />
            </h1>
          ) : (
            <span />
          )}
          <Link to="/saved" className="quiet-link">Back to Saved</Link>
        </div>
        {error && <Failed message={error.message} retry={reload} />}
        {!ids.length && <Empty title="No pieces chosen">Tick up to three pieces on Saved, then present them.</Empty>}
        <div className="present-grid">
          {data?.map((p) => (
            <article key={p.id}>
              <div className="tile present-tile">
                <img className="photo" src={p.img_large} alt={p.name} />
              </div>
              <div>
                <h2>{p.name}</h2>
                {p.brand && <p className="present-brand muted">{p.brand}</p>}
                <p className="present-facts">
                  {[p.material, p.colour].filter(Boolean).join(', ') || 'Material and colour not listed'}
                  <br />
                  {size(p)}
                </p>
              </div>
            </article>
          ))}
        </div>
      </main>
      <Footer />
    </div>
  );
}
