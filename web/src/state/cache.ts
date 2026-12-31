// What each history entry showed, so that Back returns to the same view.
import type { Card, SearchResult } from '../api/types';

export type FeedView = { items: Card[]; feed: string | null; hasMore: boolean };
export const feedCache = new Map<string, FeedView>();
export const searchCache = new Map<string, SearchResult>();
export const clearFeedCache = () => feedCache.clear();
