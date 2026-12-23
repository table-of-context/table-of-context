import type { TableOfContextCatalogRow } from './table_of_context_catalog_row'

export interface TableOfContextCatalogUpdate {
  revision: string
  domains: TableOfContextCatalogRow[]
}
