import assert from 'node:assert/strict'
import test from 'node:test'
import { checkDesign, compareStyles, structureIssues } from './design-compliance.mjs'

const file = 'src/components/products/Inventory.vue'
// Exercise real Vue and CSS parsing without depending on the current catalogue contents.
function page(template) {
  return structureIssues(file, '<template>\n' + template + '\n</template>')
}

test('shared surfaces own one table even through template branches', () => {
  // Direct table sections are expected. Sample code and comments should not be flagged.
  assert.deepEqual(
    page(
      '<TableOfContextTableSurface><!-- <table> --><thead/><tbody/></TableOfContextTableSurface><table/>',
    ),
    [],
  )
  for (const tag of ['table', 'table-of-context-table-surface', 'TableOfContextTableSurface']) {
    const issues = page(
      '<TableOfContextTableSurface><template v-if="ready">\n<' +
        tag +
        '/></template></TableOfContextTableSurface>',
    )
    assert.deepEqual(
      issues.map(({ rule, line }) => [rule, line]),
      [['nested-table', 3]],
    )
  }
})

test('only definite nested page frames block a change', () => {
  // The host may embed a page or choose its presentation at runtime.
  for (const child of ['embedded', ':embedded="inDomain"', 'v-bind="options"']) {
    assert.deepEqual(
      page('<TableOfContextPage><TableOfContextPage ' + child + '/></TableOfContextPage>'),
      [],
    )
  }
  assert.deepEqual(page('<TableOfContextPage v-if="ready"/><TableOfContextPage v-else/>'), [])
  assert.deepEqual(
    page('<TableOfContextPage embedded><TableOfContextPage/></TableOfContextPage>'),
    [],
  )
  assert.equal(
    page(
      '<TableOfContextPage><div><table-of-context-page :embedded="false"/></div></TableOfContextPage>',
    )[0].rule,
    'nested-page-frame',
  )
})

test('block private wrappers and title typography but allow public fields, exclusions and owners', () => {
  // Shared panel classes for search controls are intentionally available to slots.
  const sources = new Map([
    [
      file,
      `<template><div/></template><style scoped>
      .page :deep(.table-of-context-filter-panel__body) { display: contents }
      .page :deep(.table-of-context-filter-panel__search-control) { display: flex }
      .detail-card__title > a { color: inherit }
      h2:where(:not(.detail-card__title)) { font-size: 1rem }
      .page :deep(.detail-card__identity), .heading { font-size: 1rem }
    </style>`,
    ],
    [
      'src/components/shared/TableOfContextDetailCard.vue',
      '<template><div/></template><style>.detail-card__title { font: inherit }</style>',
    ],
    [
      'src/components/shared/TableOfContextFilterPanel.vue',
      '<template><div/></template><style>.table-of-context-filter-panel__heading { display: flex }</style>',
    ],
    ['src/components/products/list.css', '.detail-card__title {color:red}'],
  ])
  assert.deepEqual(
    checkDesign(sources).issues.map((item) => item.property),
    ['display', 'font-size', 'color'],
  )
})

test('exceptions must explain an exact active declaration and cannot cover a second occurrence', () => {
  // An old approval cannot mask a different value, feature or duplicate override.
  const entry = {
    file,
    selector: '.detail-card__title',
    property: 'font-size',
    value: '1rem',
    reason: 'Compact variant',
    owner: 'Products',
    test: 'Inventory.test.ts',
  }
  const rule = '.detail-card__title { font-size: 1rem }'
  const sources = new Map([[file, '<template><div/></template><style>' + rule + '</style>']])
  assert.deepEqual(checkDesign(sources, [entry]).issues, [])
  for (const key of Object.keys(entry)) {
    assert.equal(checkDesign(sources, [{ ...entry, [key]: ' ' }]).issues.length, 2)
  }
  assert.equal(checkDesign(new Map(), [entry]).issues[0].rule, 'invalid-exception')
  assert.equal(
    checkDesign(
      new Map([[file, '<template><div/></template><style>' + rule + rule + '</style>']]),
      [entry],
    ).issues.length,
    1,
  )
})

test('report new candidates despite equal totals and ignore line movement', () => {
  // Replacing an old literal with a new one must be visible even when the net count is zero.
  const inspect = (css) => checkDesign(new Map([['src/components/list.css', css]]))
  const old = inspect('.item{margin:8px; gap:4px}')
  const current = inspect('\n.item{margin:8px; gap:6px}')
  assert.deepEqual(current.issues, [])
  assert.deepEqual(
    compareStyles(old.inventory, current.inventory).map((item) => item.value),
    ['6px'],
  )
  const copy = inspect('.item{margin:8px; margin:8px}')
  assert.equal(compareStyles(old.inventory, copy.inventory).length, 1)
  assert.deepEqual(compareStyles(old.inventory, old.inventory), [])
})
