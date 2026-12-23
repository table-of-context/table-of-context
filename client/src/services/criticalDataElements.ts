import { listGlossaries } from './glossaries'
import { apiFetch, ApiError, request } from './auth'
import type { CDECreate } from './generated/cdecreate'
import type { CDEPatch } from './generated/cdepatch'
import type { CDEResponse } from './generated/cderesponse'
import type { CDEPage } from './generated/cdepage'
import type { CDEOptions } from './generated/cdeoptions'
import type { CDEPermissions } from './generated/cdepermissions'
import type { CDEStatistics } from './generated/cdestatistics'
import type { CatalogueSummary } from './generated/catalogue_summary'
import type { BusinessTerm } from './businessTerms'
export type CDE = CDEResponse
export type { CDECreate, CDEPatch, CDEOptions, CDEPermissions, CDEStatistics }
const base = '/critical-data-elements'
export const listCDEs = (params: URLSearchParams, signal?: AbortSignal) =>
  // Search and pagination stay on the server, including private-Term visibility.
  request<CDEPage>(`${base}?${params}`, 'GET', undefined, undefined, signal)
export const getCDE = (id: number) => request<CDE>(`${base}/${id}`, 'GET')
export const getCDEOptions = () => request<CDEOptions>(`${base}/options`, 'GET')
export const getCDEPermissions = (id: number) =>
  request<CDEPermissions>(`${base}/${id}/permissions`, 'GET')
export const getCDEStatistics = () => request<CDEStatistics>(`${base}/statistics`, 'GET')
export const getCDEAssets = (id: number, offset: number) =>
  request<CatalogueSummary[]>(`${base}/${id}/assets?offset=${offset}&limit=10`, 'GET')
export function createCDETermSearch() {
  // Share readable glossary names across searches only while this designation dialog is open.
  let names: Map<number, string> | undefined
  return async (query: string, signal?: AbortSignal) => {
    // Search existing Terms without changing eligibility or the identity used for designation.
    const terms = await request<BusinessTerm[]>(
      `/business-terms?q=${encodeURIComponent(query)}&archived=false&limit=20`,
      'GET',
      undefined,
      undefined,
      signal,
    )
    if (!terms.length) return []

    // Cache only successful reads. A retry owns its request even if an old transport stalls.
    signal?.throwIfAborted()
    if (!names) {
      try {
        const glossaries = await listGlossaries(undefined, signal)
        signal?.throwIfAborted()
        names = new Map(glossaries.map(({ id, name }) => [id, name]))
      } catch {
        // A catalogue outage still permits designation. Cancellation ends this search.
        signal?.throwIfAborted()
      }
    }
    return terms.map((term) => {
      // Only add a reference when the visible name, glossary and status would be identical.
      const glossary = names?.get(term.glossary_id)
      const collisions = terms.filter(
        (other) =>
          other.id !== term.id &&
          other.name === term.name &&
          other.status === term.status &&
          names?.get(other.glossary_id) === glossary,
      )
      const reference = collisions.some((other) => other.glossary_id === term.glossary_id)
        ? `Term #${term.id}`
        : collisions.length > 0 && `Glossary #${term.glossary_id}`
      return {
        value: term.id,
        label: term.name,
        description: [glossary, reference, term.status].filter(Boolean).join(' · '),
      }
    })
  }
}
export class CDEValidationError extends ApiError {
  // Preserve field-level validation without changing the shared client error contract.
  constructor(
    message: string,
    readonly fields: Record<string, string>,
  ) {
    super(message, 422)
  }
}
async function write(
  path: string,
  method: 'POST' | 'PATCH',
  body?: CDECreate | CDEPatch,
  version?: number,
): Promise<CDE> {
  // If-Match protects lifecycle decisions and edits of the reviewed representation.
  const response = await apiFetch(path, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(version === undefined ? {} : { 'If-Match': `"${version}"` }),
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  })
  if (!response.ok) {
    const payload: { detail?: string | { loc: (string | number)[]; msg: string }[] } =
      await response.json().catch(() => ({}))
    if (response.status === 422 && Array.isArray(payload.detail))
      throw new CDEValidationError(
        'Check the highlighted fields.',
        Object.fromEntries(
          payload.detail.map((issue) => [String(issue.loc[issue.loc.length - 1]), issue.msg]),
        ),
      )
    throw new ApiError(
      response.status === 412
        ? 'This CDE changed since you opened it. Close and reopen to review the latest version before saving.'
        : typeof payload.detail === 'string'
          ? payload.detail
          : 'Unable to save the CDE. Please retry.',
      response.status,
    )
  }
  return response.json() as Promise<CDE>
}
export const createCDE = (data: CDECreate) => write(base, 'POST', data)
export const updateCDE = (row: CDE, data: CDEPatch) =>
  write(`${base}/${row.id}`, 'PATCH', data, row.row_version)
export const transitionCDE = (row: CDE, action: 'approve' | 'retire' | 'reactivate') =>
  write(`${base}/${row.id}/${action}`, 'POST', undefined, row.row_version)
export const cdeLabel = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).toLowerCase()

// Keep governance indicators identical in catalogue rows, detail headers and editors.
export const cdeCriticalityTone = (value: CDE['criticality']) =>
  value === 'CRITICAL' ? 'danger' : value === 'HIGH' ? 'warning' : 'neutral'
export const cdeStatusTone = (value: CDE['status']) =>
  value === 'APPROVED' ? 'success' : value === 'PROPOSED' ? 'info' : 'neutral'
