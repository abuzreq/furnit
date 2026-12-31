import { memo } from 'react';
import { Link } from 'react-router-dom';
import type { Card } from '../api/types';
import { useStore } from '../state/store';
import { summary } from '../util';
import { LikeDislike, SaveIcon } from './ReactionButtons';

export function PieceCard({ card }: { card: Card }) {
  const faded = useStore().reactionOf(card) === -1;
  return (
    <article className={faded ? 'card faded' : 'card'}>
      <div className="tile card-tile">
        <Link to={`/piece/${encodeURIComponent(card.id)}`} className="card-photo">
          <img className="photo" src={card.img} alt={card.name} loading="lazy" decoding="async" />
        </Link>
        <SaveIcon card={card} className="on-photo" />
      </div>
      <div className="card-row">
        <div className="card-text">
          <div className="strong">{card.name}</div>
          <div className="muted">{summary(card)}</div>
        </div>
        <div className="card-actions">
          <LikeDislike card={card} />
        </div>
      </div>
    </article>
  );
}

export const Grid = memo(function Grid({ cards, className = '' }: { cards: Card[]; className?: string }) {
  return (
    <div className={`grid ${className}`}>
      {cards.map((c) => (
        <PieceCard key={c.id} card={c} />
      ))}
    </div>
  );
});

export const SkeletonGrid = ({ count = 8 }: { count?: number }) => (
  <div className="grid" aria-hidden="true">
    {Array.from({ length: count }, (_, i) => (
      <div key={i} className="card">
        <div className="tile card-tile skeleton" />
        <div className="skeleton line" />
        <div className="skeleton line short" />
      </div>
    ))}
  </div>
);
