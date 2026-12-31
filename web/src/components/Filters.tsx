// The dropdown filters shared by the Shop and Explore. What is chosen lives in the URL.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useStore } from '../state/store';
import { capital } from '../util';
import { Chevron } from './Icons';

export const FILTER_KEYS = ['type', 'material', 'colour', 'brand', 'width_max'] as const;

/** Only the filters from a URL query, in a fixed order, ready for the API. */
export const filterQuery = (params: URLSearchParams) =>
  new URLSearchParams(FILTER_KEYS.flatMap((k) => (params.get(k) ? [[k, params.get(k)!]] : []))).toString();

type Option = { value: string; label: string };

function Filter({ name, value, options, onPick }: { name: string; value: string; options: Option[]; onPick: (v: string) => void }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const menu = useRef<HTMLUListElement>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: PointerEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      setOpen(false);
      box.current?.querySelector('button')?.focus();
    };
    window.addEventListener('pointerdown', away);
    window.addEventListener('keydown', esc);
    return () => {
      window.removeEventListener('pointerdown', away);
      window.removeEventListener('keydown', esc);
    };
  }, [open]);
  // A menu that would run off the right edge is moved back onto the screen.
  useLayoutEffect(() => {
    const el = menu.current;
    if (!el) return;
    const over = el.getBoundingClientRect().right - (document.documentElement.clientWidth - 8);
    if (over > 0) el.style.marginLeft = `${-over}px`;
  }, [open]);
  const chosen = options.find((o) => o.value === value)?.label;
  return (
    <div className="filter" ref={box} onBlur={(e) => e.relatedTarget && !box.current?.contains(e.relatedTarget) && setOpen(false)}>
      <button type="button" className={value ? 'pill set' : 'pill'} aria-expanded={open} onClick={() => setOpen(!open)}>
        {chosen ? `${name}: ${chosen}` : name}
        <Chevron />
      </button>
      {open && (
        <ul className="menu" aria-label={name} ref={menu}>
          {[{ value: '', label: 'Any' }, ...options].map((o) => (
            <li key={o.value}>
              <button
                type="button"
                aria-pressed={o.value === value}
                onClick={() => {
                  onPick(o.value);
                  setOpen(false);
                  box.current?.querySelector('button')?.focus();
                }}
              >
                {o.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

type Props = {
  params: URLSearchParams;
  onPick: (key: (typeof FILTER_KEYS)[number], value: string) => void;
  /** The Shop chooses the type from the header, so only Explore shows it here. */
  withType?: boolean;
};

export function PieceFilters({ params, onPick, withType = false }: Props) {
  const { meta } = useStore();
  const widths = meta
    ? [60, 90, 120, 160, 200, 250].filter((w) => w > meta.filters.width.min && w < meta.filters.width.max)
    : [];
  const words = (list: string[]) => list.map((v) => ({ value: v, label: capital(v) }));
  const filter = (key: (typeof FILTER_KEYS)[number], name: string, options: Option[]) => (
    <Filter name={name} value={params.get(key) ?? ''} options={options} onPick={(v) => onPick(key, v)} />
  );
  return (
    <>
      {withType && filter('type', 'Type', (meta?.types.filter((t) => t.count > 0) ?? []).map((t) => ({ value: t.id, label: t.label })))}
      {filter('material', 'Material', words(meta?.filters.materials ?? []))}
      {filter('colour', 'Colour', words(meta?.filters.colours ?? []))}
      {filter('width_max', 'Width', widths.map((w) => ({ value: String(w), label: `Up to ${w} cm` })))}
      {filter('brand', 'Brand', (meta?.filters.brands ?? []).map((b) => ({ value: b.name, label: b.name })))}
    </>
  );
}
