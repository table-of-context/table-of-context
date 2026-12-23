import type { AssistantPageContext } from './assistant_page_context'

export interface ChatRequest {
  message: string
  request_id: string
  scope?: "table-of-context" | "use_case_inspiration"
  page_context?: AssistantPageContext | null
}
