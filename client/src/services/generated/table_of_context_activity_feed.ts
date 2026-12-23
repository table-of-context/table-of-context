import type { TableOfContextActivityFeedItem } from './table_of_context_activity_feed_item'
import type { TableOfContextActivitySummary } from './table_of_context_activity_summary'

export interface TableOfContextActivityFeed {
  items: TableOfContextActivityFeedItem[]
  total: number
  summary: TableOfContextActivitySummary
}
