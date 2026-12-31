import { useEffect, useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client';
import { Empty, Failed } from '../components/Empty';
import { Bookmark } from '../components/Icons';
import { Grid } from '../components/PieceCard';
import { LikeDislike } from '../components/ReactionButtons';
import { useStore } from '../state/store';
import { useData } from '../state/useData';
import { cm, listed, useTitle } from '../util';

/** Start a search from this piece: "tables that go with this sofa". */
function GoWith({ id, type }: { id: string; type: string }) {
  const { meta } = useStore();
  const navigate = useNavigate();
  const [text, setText] = useState('');
  const go = (q: string) => navigate(`/search?${new URLSearchParams({ q, piece: id })}`);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (text.trim()) go(text.trim());
  };
  return (
    <section className="go-with">
      <div>
        <h2>Find pieces to go with it</h2>
        <p className="muted">Choose what you need next. We look for the same feel.</p>
      </div>
      <div className="row">
        {meta?.types.filter((t) => t.count > 0 && t.id !== type && t.id !== 'other').map((t) => (
          <button key={t.id} type="button" className="pill" onClick={() => go(t.label.replace(/ and .*/, ''))}>{t.label}</button>
        ))}
      </div>
      <form className="row" onSubmit={submit}>
        <input className="field" type="text" value={text} onChange={(e) => setText(e.target.value)} placeholder="Or say it: low walnut coffee table" aria-label="Describe what should go with this piece" />
        <button type="submit" className="btn">Search</button>
      </form>
    </section>
  );
}

export default function Piece() {
  const { id = '' } = useParams();
  const { ingest, savedOf, setSaved, reactionOf } = useStore();
  const { data, error, reload } = useData(`piece:${id}`, () => api.piece(id), (d) => ingest([d.piece, ...d.similar]));
  const location = useLocation();
  const navigate = useNavigate();
  const type = data?.piece.type;
  useTitle(data?.piece.name ?? '');

  // Lets the header mark this piece's category.
  useEffect(() => {
    if (type && location.state?.type !== type) navigate(location, { replace: true, state: { ...location.state, type, keepScroll: true } });
  }, [type, location.key]);

  if (error?.status === 404) {
    return (
      <main className="page">
        <Empty title="That piece is not in the shop" actions={<Link to="/" className="btn dark">Back to the shop</Link>} />
      </main>
    );
  }
  if (!data) {
    return (
      <main className="page">
        {error ? <Failed message={error.message} retry={reload} /> : (
          <div className="piece" role="status" aria-label="Loading">
            <div className="tile piece-photo skeleton" />
            <div className="piece-info"><div className="skeleton line" /><div className="skeleton line short" /></div>
          </div>
        )}
      </main>
    );
  }

  const { piece, similar } = data;
  const saved = savedOf(piece);
  const rows = [
    ['Material', listed(piece.material)],
    ['Colour', listed(piece.colour)],
    ['Width', cm(piece.width_cm)],
    ['Depth', cm(piece.depth_cm)],
    ['Height', cm(piece.height_cm)],
  ];
  return (
    <main className="page piece-page">
      <div className="piece">
        <div className={reactionOf(piece) === -1 ? 'tile piece-photo faded' : 'tile piece-photo'}>
          <img className="photo" src={piece.img_large} alt={piece.name} />
        </div>
        <div className="piece-info">
          <div>
            <h1>{piece.name}</h1>
            {piece.brand && <p className="piece-brand muted">{piece.brand}</p>}
          </div>
          <dl className="specs">
            {rows.map(([k, v]) => (
              <div key={k}>
                <dt className="muted">{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          <div className="row">
            <button type="button" className="btn dark" aria-pressed={saved} onClick={() => setSaved(piece, !saved)}>
              <Bookmark fill={saved ? 'currentColor' : 'none'} />
              {saved ? 'Saved' : 'Save'}
            </button>
            <LikeDislike card={piece} outlined />
          </div>
          <Link to={`/explore/${encodeURIComponent(piece.id)}`} className="explore-link">Explore from this piece</Link>
        </div>
      </div>
      <GoWith key={piece.id} id={piece.id} type={piece.type} />
      {similar.length > 0 && (
        <section className="similar">
          <h2>Looks similar</h2>
          <Grid cards={similar} className="short" />
        </section>
      )}
    </main>
  );
}
