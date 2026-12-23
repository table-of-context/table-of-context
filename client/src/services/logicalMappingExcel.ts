import { checkedWorkbook, downloadWorkbook } from './assetDefinitions'
import type { MappingExcelPreview } from './generated/mapping_excel_preview'

function path(modelId: number) {
  // Excel always covers a single published model, regardless of diagram expansion.
  return `/logical-data-models/${modelId}/physical-mappings/excel`
}

export async function exportMappings(modelId: number, signal?: AbortSignal) {
  // Keep the catalogue session on the download and reuse the Asset workbook transport.
  const response = await checkedWorkbook(path(modelId), { method: 'GET', signal })
  await downloadWorkbook(response, `model-${modelId}-physical-mappings.xlsx`)
}

export async function reviewMappings(
  modelId: number,
  file: File,
  token?: string,
): Promise<MappingExcelPreview> {
  // Confirmation resubmits exactly the reviewed workbook with its short-lived approval.
  const body = new FormData()
  body.set('file', file)
  if (token) body.set('token', token)
  const response = await checkedWorkbook(`${path(modelId)}/${token ? 'import' : 'preview'}`, {
    method: 'POST',
    body,
  })
  return response.json()
}
