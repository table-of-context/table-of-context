export interface MappingExcelRow {
  sheet: string
  row: number
  concept: string
  current: string | null
  target: string | null
  result: "New" | "Updated" | "Cleared" | "Unchanged" | "Unmapped" | "Error"
  error: string | null
}
