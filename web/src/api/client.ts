import type { Card, Counts, Detail, Exercise, Explore, Feed, Lab, Liked, Meta, Order, Reaction, SearchResult } from './types';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type Fetcher = (url: string, init?: RequestInit) => Promise<Response>;

let fetcherPromise: Promise<Fetcher> | null = null;
function fetcher(): Promise<Fetcher> {
  if (!fetcherPromise) {
    // The DEV check comes first so that production builds drop the mock entirely.
    fetcherPromise =
      import.meta.env.DEV && import.meta.env.VITE_MOCK === '1'
        ? import('./mock').then((m) => m.mockFetch)
        : Promise.resolve((url: string, init?: RequestInit) => fetch(url, init));
  }
  return fetcherPromise;
}

async function raw<T>(url: string, init?: RequestInit): Promise<T> {
  const send = await fetcher();
  let res: Response;
  try {
    res = await send(url, { credentials: 'same-origin', ...init });
  } catch {
    throw new ApiError(0, 'We could not reach the shop. Check your connection and try again.');
  }
  if (!res.ok) {
    let message = 'Something went wrong. Please try again.';
    try {
      const body = await res.json();
      if (typeof body?.message === 'string') message = body.message;
    } catch {
      /* no JSON body */
    }
    throw new ApiError(res.status, message);
  }
  return (await res.json()) as T;
}

// The first request sets the visitor cookie. Everything else waits for it, so that
// parallel first requests cannot end up as two different visitors.
let metaPromise: Promise<Meta> | null = null;
export function getMeta(): Promise<Meta> {
  if (!metaPromise) {
    metaPromise = raw<Meta>('/api/meta').catch((e) => {
      metaPromise = null;
      throw e;
    });
  }
  return metaPromise;
}
export const refreshMeta = () => {
  metaPromise = null;
  return getMeta();
};

// Writes run one at a time and in order. Reads wait for the writes made before them,
// so a new page of pieces always sees the latest like.
let writes: Promise<unknown> = Promise.resolve();

async function read<T>(url: string, init?: RequestInit): Promise<T> {
  await getMeta().catch(() => undefined);
  await writes;
  return raw<T>(url, init);
}

function write<T>(url: string, init: RequestInit): Promise<T> {
  const run = writes.then(async () => {
    await getMeta().catch(() => undefined);
    return raw<T>(url, init);
  });
  writes = run.catch(() => undefined);
  return run;
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  feed: (params: URLSearchParams) => read<Feed>(`/api/feed?${params}`),
  piece: (id: string) => read<{ piece: Detail; similar: Card[] }>(`/api/pieces/${encodeURIComponent(id)}`),
  react: (id: string, value: Reaction) => write<{ counts: Counts }>('/api/react', json('POST', { id, value })),
  undo: () => write<{ undone: boolean; counts: Counts }>('/api/undo', { method: 'POST' }),
  exercise: (body: { session?: string; tapped?: string[]; more?: boolean }) => write<Exercise>('/api/exercise', json('POST', body)),
  search: (text: string, photo: File | null, order: Order, ignore: string[], piece = '') => {
    const form = new FormData();
    if (text) form.append('text', text);
    if (photo) form.append('photo', photo);
    if (piece) form.append('piece', piece);
    form.append('order', order);
    if (ignore.length) form.append('ignore', ignore.join(','));
    return read<SearchResult>('/api/search', { method: 'POST', body: form });
  },
  explore: (id: string, seen: string[], filters: string) => {
    const params = new URLSearchParams(filters);
    params.set('per', '3');
    if (seen.length) params.set('seen', seen.join(','));
    return read<Explore>(`/api/explore/${encodeURIComponent(id)}?${params}`);
  },
  liked: () => read<Liked>('/api/liked'),
  group: (item_ids: string[], value: 1 | -1) =>
    write<{ counts: Counts }>('/api/groups', json('POST', { item_ids, value })),
  saved: () => read<{ items: Detail[] }>('/api/saved'),
  save: (id: string, on: boolean) =>
    write<{ counts: Counts }>(`/api/saved/${encodeURIComponent(id)}`, { method: on ? 'PUT' : 'DELETE' }),
  reset: () => write<{ counts: Counts }>('/api/reset', { method: 'POST' }),
  lab: (key: string) => read<Lab>('/api/lab', { headers: { 'X-Lab-Key': key } }),
};
