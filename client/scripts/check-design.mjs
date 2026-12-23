import { execFileSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { designSources, inspectInventory } from './design-inventory.mjs'
import { checkDesign, compareStyles } from './design-compliance.mjs'
import exceptions from './design-exceptions.json' with { type: 'json' }

const root = fileURLToPath(new URL('../', import.meta.url))
// Read the comparison tree without changing the checkout or running code from the base revision.
function baseSources(ref) {
  const git = (args, input) =>
    execFileSync('git', args, { cwd: root, input, maxBuffer: 64 * 1024 * 1024 })
  const tree = git(['ls-tree', '-rz', '--end-of-options', ref, '--', 'src']).toString().split('\0')
  const files = tree.filter((row) => /\.(vue|css)$/.test(row))
  if (!files.length) throw new Error('No client styles found at ' + ref)
  const data = git(
    ['cat-file', '--batch'],
    files.map((row) => row.split('\t')[0].split(' ')[2] + '\n').join(''),
  )
  let offset = 0
  const sources = new Map()
  for (const row of files) {
    // Git reports byte lengths, including multibyte labels in templates.
    const start = data.indexOf(10, offset) + 1
    const size = Number(data.toString('utf8', offset, start).split(' ')[2])
    if (!Number.isInteger(size)) throw new Error('Unable to read ' + row)
    sources.set(row.slice(row.indexOf('\t') + 1), data.toString('utf8', start, start + size))
    offset = start + size + 1
  }
  return sources
}

// A newly created branch has no previous tip. Its current tree is the initial advisory baseline.
const requested = process.env.DESIGN_BASE
const base = !requested || /^0{40}$/.test(requested) ? 'HEAD' : requested
const before = inspectInventory(baseSources(base))
const { inventory, issues } = checkDesign(await designSources(root), exceptions)
// A documented exception must keep pointing to an executable regression suite.
for (const { file, test } of exceptions) {
  if (
    typeof test === 'string' &&
    (!/^(src|e2e)\/.*\.(test\.ts|spec\.mjs)$/.test(test) ||
      test.includes('..') ||
      !existsSync(path.join(root, test)))
  )
    issues.push({
      file,
      rule: 'missing-exception-test',
      fix: 'Name an existing test path relative to client.',
      test,
    })
}
const added = compareStyles(before, inventory)
// Show actionable differences first. Broad style signals stay advisory until reviewed.
console.log('New style candidates against', base, added.length)
for (const item of added) console.log(JSON.stringify(item))
for (const issue of issues) console.error(JSON.stringify(issue))
console.log('Declaration counts by category and owner (before -> after)')
for (const flag of [
  ...new Set([...Object.keys(before.counts), ...Object.keys(inventory.counts)]),
].sort()) {
  for (const owner of ['feature', 'shared', 'foundation']) {
    const old = before.counts[flag]?.[owner]?.declarations ?? 0
    const current = inventory.counts[flag]?.[owner]?.declarations ?? 0
    if (old || current) console.log(flag, owner, old, '->', current)
  }
}
console.log('Blocking design issues', issues.length)
if (issues.length) process.exitCode = 1
