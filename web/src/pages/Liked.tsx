import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import type { Card, Counts, Group } from '../api/types';
import { Empty, Failed } from '../components/Empty';
import { ThumbDown, ThumbUp } from '../components/Icons';
import { Grid } from '../components/PieceCard';
import { useStore } from '../state/store';
import { useData } from '../state/useData';
import { useTitle } from '../util';

const Thumbs = ({ cards }: { cards: Card[] }) => (
  <div className="thumbs">
    {cards.map((c) => (
      <Link key={c.id} to={`/piece/${encodeURIComponent(c.id)}`} className="tile thumb" title={c.name}>
        <img className="photo" src={c.img} alt={c.name} loading="lazy" />
      </Link>
    ))}
  </div>
);

export default function Liked() {
  const { ingest, setCounts, tasteChanged, forget, notify, react, reactionOf } = useStore();
  const { data, error, reload } = useData('liked', api.liked, (d) =>
    ingest([...d.groups.flatMap((g) => g.items), ...d.others, ...d.disliked]),
  );
  const [busy, setBusy] = useState(false);
  const [restored, setRestored] = useState<string[]>([]);
  const dialog = useRef<HTMLDialogElement>(null);
  useTitle('Liked');

  const run = async (change: () => Promise<{ counts: Counts }>, after?: () => void) => {
    setBusy(true);
    try {
      const { counts } = await change();
      setCounts(counts);
      tasteChanged();
      after?.();
      setRestored([]);
      reload();
    } catch {
      notify('That did not work. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  const correct = (g: Group, value: 1 | -1) => {
    if (g.state === value) return;
    run(() => api.group(g.items.map((c) => c.id), value), () => notify('Noted. Your recommendations will follow.'));
  };

  const restore = async (card: Card) => {
    setRestored((r) => [...r, card.id]);
    if (await react(card, 0)) reload();
    else setRestored((r) => r.filter((id) => id !== card.id));
  };

  const disliked = data?.disliked.filter((c) => !restored.includes(c.id) && reactionOf(c) !== 1) ?? [];
  const nothing = data && !data.groups.length && !data.others.length;

  return (
    <main className="page liked">
      <div className="title-row">
        <div>
          <h1>Liked</h1>
          <p className="lead muted">Your likes, grouped by look. They shape what we recommend.</p>
        </div>
        <div className="row">
          <button type="button" className="btn" disabled={busy || !data?.can_undo} onClick={() => run(api.undo, () => notify('Undone.'))}>
            Undo
          </button>
          <Link to="/start" className="btn dark">Pick a few more</Link>
        </div>
      </div>

      {error && <Failed message={error.message} retry={reload} />}
      {!data && !error && <p className="muted" role="status">Loading…</p>}

      {nothing && (
        <Empty
          title="Nothing liked yet"
          actions={
            <>
              <Link to="/" className="btn">Browse the shop</Link>
              <Link to="/start" className="btn dark">Pick a few</Link>
            </>
          }
        >
          Tap the thumb on any piece you like and it will appear here.
        </Empty>
      )}

      {data?.summary && (
        <section className="noticed" aria-labelledby="noticed-title">
          <h2 id="noticed-title">{data.summary.title}</h2>
          <p>{data.summary.sentences.join(' ')}</p>
          <p className="muted">
            {data.groups.length > 0 ? 'Not quite you? Use More or Less like this below, or ' : 'Not quite you? You can '}
            <Link to="/start">pick a few more</Link>.
          </p>
        </section>
      )}

      {data?.groups.map((g) => (
        <section key={g.id}>
          <div className="group-head">
            <h2>{g.name}</h2>
            <div className="row">
              <button type="button" className="btn toggle" aria-pressed={g.state === 1} disabled={busy} onClick={() => correct(g, 1)}>
                <ThumbUp />
                More like this
              </button>
              <button type="button" className="btn toggle" aria-pressed={g.state === -1} disabled={busy} onClick={() => correct(g, -1)}>
                <ThumbDown />
                Less like this
              </button>
            </div>
          </div>
          <Thumbs cards={g.items} />
        </section>
      ))}

      {data && data.others.length > 0 && (
        <section>
          <h2>{data.groups.length ? 'Also liked' : 'Your likes'}</h2>
          <Grid cards={data.others} className="short" />
        </section>
      )}

      {disliked.length > 0 && (
        <section>
          <h2 className="small-title">Disliked</h2>
          <ul className="disliked">
            {disliked.map((c) => (
              <li key={c.id}>
                <Link to={`/piece/${encodeURIComponent(c.id)}`} className="tile">
                  <img className="photo" src={c.img} alt={c.name} loading="lazy" />
                </Link>
                <button type="button" className="text-btn" aria-label={`Restore ${c.name}`} onClick={() => restore(c)}>
                  Restore
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {data && (data.can_undo || !nothing) && (
        <div>
          <button type="button" className="text-btn" onClick={() => dialog.current?.showModal()}>
            Start again
          </button>
        </div>
      )}

      <dialog ref={dialog} aria-labelledby="reset-title">
        <h2 id="reset-title">Start again?</h2>
        <p>This clears your likes, dislikes and saved pieces. It cannot be undone.</p>
        <form method="dialog" className="row end">
          <button className="btn" autoFocus>Keep them</button>
          <button className="btn dark" onClick={() => run(api.reset, forget)}>Start again</button>
        </form>
      </dialog>
    </main>
  );
}
