import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  createCDE,
  createCDETermSearch,
  updateCDE,
  transitionCDE,
  listCDEs,
  CDEValidationError,
} from './criticalDataElements'
import type { CDE } from './criticalDataElements'
import { ApiError } from './auth'
afterEach(() => vi.unstubAllGlobals())
describe('CDE API contract', () => {
  it('distinguishes same-named Terms by glossary and status throughout a designation', async () => {
    // The chosen ID must still identify the Term, even when glossary order differs.
    const terms = [
      { id: 1, name: 'Balance', glossary_id: 8, status: 'published' },
      { id: 2, name: 'Balance', glossary_id: 5, status: 'draft' },
    ]
    const fetch = vi.fn(async (url: string) =>
      Response.json(
        url.startsWith('/api/glossaries?')
          ? [
              { id: 5, name: 'Payments' },
              { id: 8, name: 'Accounts' },
            ]
          : terms,
      ),
    )
    vi.stubGlobal('fetch', fetch)
    const search = createCDETermSearch()
    await search('Bal')
    expect(await search('Balance')).toEqual([
      { value: 1, label: 'Balance', description: 'Accounts · published' },
      { value: 2, label: 'Balance', description: 'Payments · draft' },
    ])
    expect(fetch).toHaveBeenCalledTimes(3)
  })
  it('keeps status visible and retries a failed glossary lookup', async () => {
    // A temporary catalogue failure should not prevent Term selection.
    const term = { id: 1, name: 'Balance', glossary_id: 8, status: 'published' }
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValueOnce(Response.json([term]))
        .mockRejectedValueOnce(new Error('Offline'))
        .mockResolvedValueOnce(Response.json([term]))
        .mockResolvedValueOnce(Response.json([{ id: 8, name: 'Accounts' }])),
    )
    const search = createCDETermSearch()
    expect((await search('Bal'))[0].description).toBe('published')
    expect((await search('Balance'))[0].description).toBe('Accounts · published')
  })
  it('distinguishes equal-status Terms when the glossary list is partial or unavailable', async () => {
    // Distinct Term IDs must stay identifiable even if only one glossary is readable.
    const terms = [1, 2, 3].map((id) => ({
      id,
      name: 'Balance',
      glossary_id: id + 10,
      status: 'published',
    }))
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(Response.json(terms))
      .mockRejectedValueOnce(new Error('Offline'))
      .mockResolvedValueOnce(Response.json(terms))
      .mockResolvedValueOnce(Response.json([{ id: 11, name: 'Accounts' }]))
    vi.stubGlobal('fetch', fetch)
    const search = createCDETermSearch()
    const choices = await search('Bal')
    expect(choices.map((row) => row.description)).toEqual([
      'Glossary #11 · published',
      'Glossary #12 · published',
      'Glossary #13 · published',
    ])
    expect(choices.map((row) => row.value)).toEqual([1, 2, 3])
    expect((await search('Balance')).map((row) => row.description)).toEqual([
      'Accounts · published',
      'Glossary #12 · published',
      'Glossary #13 · published',
    ])
  })

  it('distinguishes collisions inside the same named glossary without changing unique choices', async () => {
    const terms = [1, 2, 3].map((id) => ({
      id,
      name: 'Balance',
      glossary_id: id === 1 ? 10 : 11,
      status: 'published',
    }))
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValueOnce(Response.json(terms))
        .mockResolvedValueOnce(
          Response.json([
            { id: 10, name: 'Accounts' },
            { id: 11, name: 'Accounts' },
          ]),
        ),
    )
    const results = await createCDETermSearch()('Balance')
    expect(results.map((row) => row.description)).toEqual([
      'Accounts · Glossary #10 · published',
      'Accounts · Term #2 · published',
      'Accounts · Term #3 · published',
    ])
  })

  it('lets a retry finish independently and stops stale catalogue pagination after cancellation', async () => {
    // The old transport deliberately resolves after cancellation, even though its signal was aborted.
    let finish!: (response: Response) => void
    const term = { id: 1, name: 'Balance', glossary_id: 8, status: 'published' }
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(Response.json([term]))
      .mockReturnValueOnce(
        new Promise<Response>((resolve) => {
          finish = resolve
        }),
      )
      .mockResolvedValueOnce(Response.json([term]))
      .mockResolvedValueOnce(Response.json([{ id: 8, name: 'Accounts' }]))
      .mockResolvedValueOnce(Response.json([term]))
    vi.stubGlobal('fetch', fetch)
    const search = createCDETermSearch()
    const controller = new AbortController()
    const stale = search('Bal', controller.signal).catch((error) => error)
    await flushPromises()
    controller.abort()
    const retry = search('Balance')
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(4)
    expect(fetch.mock.calls[1][1].signal.aborted).toBe(true)
    expect((await retry)[0].description).toBe('Accounts · published')
    finish(Response.json(Array.from({ length: 100 }, (_, id) => ({ id, name: 'Old' }))))
    expect(await stale).toMatchObject({ name: 'AbortError' })
    expect((await search('Ba'))[0].description).toBe('Accounts · published')
    expect(fetch).toHaveBeenCalledTimes(5)
  })

  it('sends null enterprise scope without creating lifecycle metadata', async () => {
    // The frontend represents enterprise scope explicitly with JSON null.
    const fetch = vi.fn().mockResolvedValue(Response.json({ id: 1 }))
    vi.stubGlobal('fetch', fetch)
    await createCDE({
      business_term_id: 2,
      data_domain_id: null,
      criticality: 'CRITICAL',
      justification: 'Reliable reporting.',
    })
    const init = fetch.mock.calls[0][1] as RequestInit
    expect(fetch.mock.calls[0][0]).toBe('/api/critical-data-elements')
    expect(JSON.parse(String(init.body))).toMatchObject({ data_domain_id: null })
    expect(JSON.parse(String(init.body))).not.toHaveProperty('status')
  })
  it('sends the reviewed version on edits and lifecycle decisions', async () => {
    // Every mutation targets exactly the representation reviewed by the user.
    const fetch = vi.fn().mockImplementation(() => Promise.resolve(Response.json({ id: 1 })))
    vi.stubGlobal('fetch', fetch)
    const row = { id: 1, row_version: 7 } as CDE
    await updateCDE(row, { justification: 'Updated reasoning.' })
    await transitionCDE(row, 'approve')
    for (const call of fetch.mock.calls)
      expect((call[1] as RequestInit).headers).toMatchObject({
        'If-Match': '"7"',
        'X-Table-Of-Context-CSRF': '1',
      })
  })
  it('retains field-level FastAPI validation errors', async () => {
    // FastAPI field paths become form errors rather than an opaque generic failure.
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          Response.json(
            { detail: [{ loc: ['body', 'justification'], msg: 'Required' }] },
            { status: 422 },
          ),
        ),
    )
    await expect(
      createCDE({ business_term_id: 2, criticality: 'HIGH', justification: '' }),
    ).rejects.toMatchObject({
      fields: { justification: 'Required' },
    } satisfies Partial<CDEValidationError>)
  })
  it('explains stale record conflicts', async () => {
    // Users retain their draft but must review a current representation before retrying.
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(Response.json({ detail: 'stale' }, { status: 412 })),
    )
    await expect(updateCDE({ id: 1, row_version: 1 } as CDE, {})).rejects.toMatchObject({
      status: 412,
      message: expect.stringContaining('changed since'),
    })
  })
  it('preserves 403 and 409 responses', async () => {
    // Authorization changes and duplicate designations remain deliberate API errors.
    for (const status of [403, 409]) {
      vi.stubGlobal(
        'fetch',
        vi
          .fn()
          .mockResolvedValue(
            Response.json({ detail: 'Governance operation rejected' }, { status }),
          ),
      )
      await expect(
        createCDE({ business_term_id: 2, criticality: 'HIGH', justification: 'Reason' }),
      ).rejects.toBeInstanceOf(ApiError)
    }
  })
  it('sends filters and cancellation through the existing client', async () => {
    // Server pagination and privacy-aware counts remain the source of truth.
    const fetch = vi.fn().mockResolvedValue(Response.json({ items: [], total: 0 }))
    vi.stubGlobal('fetch', fetch)
    const controller = new AbortController()
    await listCDEs(new URLSearchParams({ search: 'Policy', offset: '10' }), controller.signal)
    expect(fetch.mock.calls[0][0]).toContain('search=Policy&offset=10')
    expect(fetch.mock.calls[0][1].signal).toBe(controller.signal)
  })
})
