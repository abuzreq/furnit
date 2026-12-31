import type { Card } from '../api/types';
import { useStore } from '../state/store';
import { Bookmark, ThumbDown, ThumbUp } from './Icons';

export function LikeDislike({ card, outlined = false }: { card: Card; outlined?: boolean }) {
  const { reactionOf, react } = useStore();
  const value = reactionOf(card);
  const cls = outlined ? 'icon-btn outlined' : 'icon-btn';
  return (
    <>
      <button type="button" className={`${cls} like`} aria-label={`Like ${card.name}`} title="Like" aria-pressed={value === 1} onClick={() => react(card, value === 1 ? 0 : 1)}>
        <ThumbUp fill={value === 1 ? 'var(--accent-soft)' : 'none'} />
      </button>
      <button type="button" className={`${cls} dislike`} aria-label={`Dislike ${card.name}`} title="Dislike" aria-pressed={value === -1} onClick={() => react(card, value === -1 ? 0 : -1)}>
        <ThumbDown fill={value === -1 ? 'var(--line-2)' : 'none'} />
      </button>
    </>
  );
}

export function SaveIcon({ card, className = '' }: { card: Card; className?: string }) {
  const { savedOf, setSaved } = useStore();
  const saved = savedOf(card);
  return (
    <button type="button" className={`icon-btn ${className}`} aria-label={`Save ${card.name}`} title={saved ? 'Saved' : 'Save'} aria-pressed={saved} onClick={() => setSaved(card, !saved)}>
      <Bookmark fill={saved ? 'currentColor' : 'none'} />
    </button>
  );
}
