import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import test from 'node:test'
import { inspectStyles, summarize } from './design-inventory.mjs'

const roles = new Set(['--font-size-card-title'])

test('keeps Vue source lines and excludes script strings and comments', () => {
  // Reviewers must be able to navigate directly to an override in a second style block.
  const source = `<script>const text = 'p { height: 40px }'</script>
<template><p style="height: 44px">Title</p></template>
<style>/* p { padding: 8px } */</style>
<style scoped>
@media (width < 700px) {
  .page :deep(h2) { font-size: .9em; }
}
</style>`
  const { findings } = inspectStyles('src/components/products/Editor.vue', source, roles)
  assert.deepEqual(
    findings.map(({ line, flags }) => [line, flags]),
    [
      [2, ['control-height-range']],
      [6, ['literal-font-size', 'deep-override']],
    ],
  )
  assert.equal(findings[1].selector, '.page :deep(h2)')
})

test('counts direct spacing once per declaration and distinguishes files from occurrences', () => {
  // Tokens, negative offsets, zeros, media queries and SVG fragments are outside this queue.
  const source = `.card {
    margin: -4px 0px;
    margin-left: calc(100% - 8px + 1em);
    padding: 0 4px 8px;
    row-gap: 2px;
    font-size: var(--font-size-card-title);
    background: url(#abc);
    width: 40px;
    max-height: 48px;
  }`
  const files = ['src/components/a.css', 'src/components/b.css', 'src/styles/detail-cards.css'].map(
    (file) => inspectStyles(file, source, roles),
  )
  assert.deepEqual(summarize(files), {
    'pixel-spacing': {
      feature: { declarations: 4, files: 2 },
      shared: { declarations: 2, files: 1 },
    },
  })
})

test('keeps inherited roles and palette definitions separate from feature usage', () => {
  // A role assignment can affect all nested cards, even when it uses another token.
  const source =
    '.compact { --font-size-card-title: var(--font-size-body); --local: var(--brand-orange, #fff); }'
  for (const file of [
    'src/styles/tokens.css',
    'src/styles/themes.css',
    'src/styles/branding-presets.css',
    'src/components/application/WelcomePage.vue',
  ]) {
    const report = inspectStyles(
      file,
      file.endsWith('.vue') ? '<style>' + source + '</style>' : source,
      roles,
    )
    assert.equal(report.owner, 'foundation')
    assert.deepEqual(
      report.findings.map((item) => item.flags),
      [['role-declaration'], ['hex-color', 'brand-reference']],
    )
  }
})

test('the design report extends the existing layout contract with the live client inventory', () => {
  // Existing page reviews rely on exactly the same page list, counts and flags.
  const cli = fileURLToPath(new URL('./audit-page-layout.mjs', import.meta.url))
  const run = (...args) =>
    JSON.parse(execFileSync(process.execPath, [cli, ...args], { maxBuffer: 16 * 1024 * 1024 }))
  const { styles, ...layouts } = run('--styles')
  assert.deepEqual(layouts, run())
  assert.ok(styles.scannedFiles > layouts.scannedComponents)
  assert.ok(styles.counts['role-declaration'].foundation.declarations > 0)
  assert.deepEqual(styles.counts, summarize(styles.files))
})
