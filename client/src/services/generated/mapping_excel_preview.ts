import type { MappingExcelRow } from './mapping_excel_row'

export interface MappingExcelPreview {
  rows: MappingExcelRow[]
  token: string | null
}
