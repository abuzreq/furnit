import { useCallback, useEffect, useRef, useState } from 'react';
import type { ApiError } from '../api/client';

const memory = new Map<string, unknown>();

/** Load something for a page. A remembered copy shows at once, then is refreshed. */
export function useData<T>(key: string, load: () => Promise<T>, onData?: (data: T) => void) {
  const [state, setState] = useState<{ key: string; data?: T; error?: ApiError }>(() => ({
    key,
    data: memory.get(key) as T | undefined,
  }));
  const [attempt, setAttempt] = useState(0);
  const fns = useRef({ load, onData });
  fns.current = { load, onData };

  useEffect(() => {
    let live = true;
    setState({ key, data: memory.get(key) as T | undefined });
    fns.current.load().then(
      (data) => {
        memory.set(key, data);
        if (!live) return;
        fns.current.onData?.(data);
        setState({ key, data });
      },
      (error: ApiError) => live && setState((s) => ({ ...s, error })),
    );
    return () => {
      live = false;
    };
  }, [key, attempt]);

  const current = state.key === key ? state : { data: memory.get(key) as T | undefined, error: undefined };
  return { data: current.data, error: current.error, reload: useCallback(() => setAttempt((n) => n + 1), []) };
}
