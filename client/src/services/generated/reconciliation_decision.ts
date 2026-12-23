export interface ReconciliationDecision {
  decision: "confirm_source_removal" | "retire_from_table_of_context"
  evidence: string
  token: string
}
