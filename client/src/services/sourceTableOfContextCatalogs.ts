import { request } from './auth'
import type { TableOfContextCatalogOptions } from './generated/table_of_context_catalog_options'
import type { TableOfContextCatalogSettings } from './generated/table_of_context_catalog_settings'
import type { TableOfContextCatalogUpdate } from './generated/table_of_context_catalog_update'

// Keep assignments and live Unity Catalog inventory scoped to the Source registration.
const path = (sourceId: number) => `/source-systems/${sourceId}/table-of-context-catalogs`

export const getTableOfContextCatalogSettings = (sourceId: number) =>
  request<TableOfContextCatalogSettings>(path(sourceId), 'GET')

export const getTableOfContextCatalogOptions = (sourceId: number) =>
  request<TableOfContextCatalogOptions>(`${path(sourceId)}/available`, 'GET')

export const saveTableOfContextCatalogSettings = (
  sourceId: number,
  data: TableOfContextCatalogUpdate,
) => request<TableOfContextCatalogSettings>(path(sourceId), 'PUT', data)
