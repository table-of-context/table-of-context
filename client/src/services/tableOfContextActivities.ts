import { request } from './auth'
import type { TableOfContextActivityFeed } from './generated/table_of_context_activity_feed'
import type { TableOfContextRecentActivity } from './generated/table_of_context_recent_activity'

export type { TableOfContextActivityFeedItem } from './generated/table_of_context_activity_feed_item'
export type { TableOfContextActivityFeed } from './generated/table_of_context_activity_feed'
export type { TableOfContextRecentActivity } from './generated/table_of_context_recent_activity'

export const listRecentTableOfContextActivities = () =>
  request<TableOfContextRecentActivity[]>('/table-of-context-activities/recent', 'GET')

export interface TableOfContextActivityFeedFilters {
  offset: number
  limit: number
  days: number | null
  eventType: TableOfContextActivityFeed['items'][number]['event_type'] | null
  search: string
}

export const listTableOfContextActivityFeed = (
  filters: TableOfContextActivityFeedFilters,
  signal?: AbortSignal,
) => {
  const query = new URLSearchParams({
    offset: String(filters.offset),
    limit: String(filters.limit),
    days: String(filters.days ?? 0),
  })
  if (filters.eventType) query.set('event_type', filters.eventType)
  if (filters.search) query.set('search', filters.search)

  return request<TableOfContextActivityFeed>(
    `/table-of-context-activities/feed?${query.toString()}`,
    'GET',
    undefined,
    undefined,
    signal,
  )
}
