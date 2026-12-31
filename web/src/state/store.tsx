// What the visitor has done: likes, dislikes, saves and the header counts.
// Changes show at once and roll back if the server says no.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { api, getMeta } from '../api/client';
import type { Card, Counts, Meta, Reaction } from '../api/types';
import { clearFeedCache } from './cache';

type Store = {
  meta: Meta | null;
  metaError: boolean;
  loadMeta: () => void;
  counts: Counts;
  reactionOf: (card: Card) => Reaction;
  savedOf: (card: Card) => boolean;
  ingest: (cards: Card[]) => void;
  react: (card: Card, value: Reaction) => Promise<boolean>;
  setSaved: (card: Card, on: boolean) => Promise<boolean>;
  /** Run a change that alters what is recommended: undo, group correction, exercise, reset. */
  setCounts: (counts: Counts) => void;
  tasteChanged: () => void;
  forget: () => void;
  tasteVersion: () => number;
  notify: (message: string) => void;
  toast: string;
};

const Context = createContext<Store | null>(null);
export const useStore = () => useContext(Context)!;

type Field<T> = Record<string, T>;

export function StoreProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [metaError, setMetaError] = useState(false);
  const [counts, setCounts] = useState<Counts>({ liked: 0, saved: 0 });
  const [reactions, setReactions] = useState<Field<Reaction>>({});
  const [saves, setSaves] = useState<Field<boolean>>({});
  const [toast, setToast] = useState('');
  const version = useRef(0);
  const pending = useRef(new Map<string, number>()); // writes in flight, per piece and field
  const confirmed = useRef(new Map<string, Reaction | boolean>()); // last value the server accepted
  const toastTimer = useRef(0);
  const latest = useRef({ reactions, saves });
  latest.current = { reactions, saves };

  const loadMeta = useCallback(() => {
    setMetaError(false);
    getMeta().then(
      (m) => {
        setMeta(m);
        setCounts(m.counts);
      },
      () => setMetaError(true),
    );
  }, []);
  useEffect(loadMeta, [loadMeta]);

  const notify = useCallback((message: string) => {
    setToast(message);
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(''), 4000);
  }, []);

  const ingest = useCallback((cards: Card[]) => {
    const busy = pending.current;
    setReactions((old) => {
      const next = { ...old };
      for (const c of cards) if (!busy.get('r' + c.id)) next[c.id] = c.reaction;
      return next;
    });
    setSaves((old) => {
      const next = { ...old };
      for (const c of cards) if (!busy.get('s' + c.id)) next[c.id] = c.saved;
      return next;
    });
  }, []);

  const tasteChanged = useCallback(() => {
    version.current += 1;
  }, []);

  const change = useCallback(
    async <T extends Reaction | boolean>(
      key: string,
      before: T,
      after: T,
      apply: (v: T) => void,
      send: () => Promise<{ counts: Counts }>,
      failed: string,
    ) => {
      const busy = pending.current;
      if (!busy.get(key)) confirmed.current.set(key, before);
      busy.set(key, (busy.get(key) ?? 0) + 1);
      apply(after);
      const settle = () => busy.set(key, busy.get(key)! - 1);
      try {
        const res = await send();
        settle();
        confirmed.current.set(key, after);
        if (![...busy.values()].some(Boolean)) setCounts(res.counts);
        return true;
      } catch {
        settle();
        if (!busy.get(key)) apply(confirmed.current.get(key) as T);
        notify(failed);
        return false;
      }
    },
    [notify],
  );

  const react = useCallback(
    (card: Card, value: Reaction) => {
      const before = latest.current.reactions[card.id] ?? card.reaction;
      const apply = (v: Reaction) => {
        const prev = latest.current.reactions[card.id] ?? card.reaction;
        latest.current.reactions = { ...latest.current.reactions, [card.id]: v };
        setReactions((old) => ({ ...old, [card.id]: v }));
        setCounts((c) => ({ ...c, liked: Math.max(0, c.liked + Number(v === 1) - Number(prev === 1)) }));
        tasteChanged();
      };
      return change('r' + card.id, before, value, apply, () => api.react(card.id, value), 'That did not save. Please try again.');
    },
    [change, tasteChanged],
  );

  const setSaved = useCallback(
    (card: Card, on: boolean) => {
      const before = latest.current.saves[card.id] ?? card.saved;
      if (before === on) return Promise.resolve(true);
      const apply = (v: boolean) => {
        const prev = latest.current.saves[card.id] ?? card.saved;
        latest.current.saves = { ...latest.current.saves, [card.id]: v };
        setSaves((old) => ({ ...old, [card.id]: v }));
        setCounts((c) => ({ ...c, saved: Math.max(0, c.saved + Number(v) - Number(prev)) }));
      };
      const failed = on ? 'That piece was not saved. Please try again.' : 'That piece was not removed. Please try again.';
      return change('s' + card.id, before, on, apply, () => api.save(card.id, on), failed);
    },
    [change],
  );

  const forget = useCallback(() => {
    setReactions({});
    setSaves({});
    clearFeedCache();
    tasteChanged();
  }, [tasteChanged]);

  const store = useMemo<Store>(
    () => ({
      meta,
      metaError,
      loadMeta,
      counts,
      reactionOf: (c) => reactions[c.id] ?? c.reaction,
      savedOf: (c) => saves[c.id] ?? c.saved,
      ingest,
      react,
      setSaved,
      setCounts,
      tasteChanged,
      forget,
      tasteVersion: () => version.current,
      notify,
      toast,
    }),
    [meta, metaError, loadMeta, counts, reactions, saves, ingest, react, setSaved, tasteChanged, forget, notify, toast],
  );

  return <Context.Provider value={store}>{children}</Context.Provider>;
}
