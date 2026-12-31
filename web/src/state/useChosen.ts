import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { Detail } from '../api/types';

const known = new Map<string, Detail>();

/** The piece a search or the shop is built around, from its id in the address. */
export function useChosen(id: string): Detail | null {
  const [, refresh] = useState(0);
  useEffect(() => {
    if (!id || known.has(id)) return;
    let live = true;
    api.piece(id).then(
      ({ piece }) => {
        known.set(id, piece);
        if (live) refresh((n) => n + 1);
      },
      () => {},
    );
    return () => {
      live = false;
    };
  }, [id]);
  return known.get(id) ?? null;
}
