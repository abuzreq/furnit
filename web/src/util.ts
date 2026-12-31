import { useEffect, useState } from 'react';

export const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
export const cm = (n: number | null) => (n === null ? 'Not listed' : `${Math.round(n)} cm`);
export const listed = (s: string | null) => (s ? capital(s) : 'Not listed');

/** "Norrby, 180 cm wide", leaving out whatever is missing. */
export const summary = (c: { brand: string | null; width_cm: number | null }) =>
  [c.brand, c.width_cm === null ? null : `${Math.round(c.width_cm)} cm wide`].filter(Boolean).join(', ');

export const TYPE_ONE: Record<string, string> = {
  chairs: 'Chair', sofas: 'Sofa', tables: 'Table', storage: 'Storage',
  beds: 'Bed', desks: 'Desk', stools: 'Stool or bench', other: 'Other',
};

export function useTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} · Furnit` : 'Furnit';
  }, [title]);
}

export function useMedia(query: string) {
  const [match, setMatch] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const m = window.matchMedia(query);
    const update = () => setMatch(m.matches);
    update();
    m.addEventListener('change', update);
    return () => m.removeEventListener('change', update);
  }, [query]);
  return match;
}

const PHOTO_LIMIT = 8 * 1024 * 1024; // the same limit as the server
export function photoProblem(file: File): string | null {
  if (!/^image\/(jpeg|png|webp)$/.test(file.type)) return 'That file is not a photo we can read. Use a JPEG, PNG or WebP.';
  if (file.size > PHOTO_LIMIT) return 'That photo is larger than 8 MB. Try a smaller one.';
  return null;
}
