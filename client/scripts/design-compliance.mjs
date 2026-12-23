import { parse } from 'vue/compiler-sfc'
import { inspectInventory } from './design-inventory.mjs'

// Dynamic embedding is decided at runtime. The UX gate checks the rendered page.
function ownsFrame(node) {
  return !node.props.some(
    (prop) =>
      prop.name === 'embedded' ||
      (prop.name === 'bind' &&
        (!prop.arg || (prop.arg.content === 'embedded' && prop.exp?.content !== 'false'))),
  )
}

// Walk template elements only. Comments, script examples and sibling branches cannot create nesting.
export function structureIssues(file, source) {
  const { descriptor, errors } = parse(source, { filename: file })
  if (errors.length) throw new Error(file + ' ' + errors[0])
  const issues = []
  // Pass ownership down one branch at a time so sibling pages remain independent.
  function visit(node, frame = false, surface = false) {
    const tag = node.tag?.toLowerCase()
    const page =
      (tag === 'tableofcontextpage' || tag === 'table-of-context-page') && ownsFrame(node)
    const table = tag === 'tableofcontexttablesurface' || tag === 'table-of-context-table-surface'
    if (frame && page)
      issues.push({
        file,
        line: node.loc.start.line,
        rule: 'nested-page-frame',
        fix: 'Use embedded for a page within an existing frame.',
      })
    if (surface && (table || tag === 'table'))
      issues.push({
        file,
        line: node.loc.start.line,
        rule: 'nested-table',
        fix: 'Supply thead and tbody directly to TableOfContextTableSurface.',
      })
    for (const child of node.children ?? []) visit(child, frame || page, surface || table)
  }
  if (descriptor.template?.ast) visit(descriptor.template.ast)
  return issues
}

// Protect the actual wrapper, leaving public field classes and slotted descendants available.
function privateRole(file, declaration) {
  const selectors = declaration.parent.selectors ?? []
  for (const selector of selectors) {
    const target = selector.trim().replace(/:deep\(([^()]*)\)$/, '$1')
    if (
      file !== 'src/components/shared/TableOfContextFilterPanel.vue' &&
      /\.table-of-context-filter-panel__(body|heading|footer|search)$/.test(target)
    )
      return 'Use the rail, toolbar or grid layout on TableOfContextFilterPanel.'
    if (
      file !== 'src/components/shared/TableOfContextDetailCard.vue' &&
      /\.detail-card__(?:title|identity)$/.test(target) &&
      /^(font|font-size|font-weight|font-family|line-height|letter-spacing|color)$/.test(
        declaration.prop,
      )
    )
      return 'Keep title typography in TableOfContextDetailCard.'
  }
}

// Bind each reviewed exception to one exact declaration. Unused entries must be removed.
export function checkDesign(sources, exceptions = []) {
  const issues = []
  const pending = new Set(exceptions)
  for (const [file, source] of sources)
    if (file.endsWith('.vue')) issues.push(...structureIssues(file, source))
  const inventory = inspectInventory(sources, (file, decl) => {
    const fix = privateRole(file, decl)
    if (!fix) return
    const { selector } = decl.parent
    const match = exceptions.find(
      (item) =>
        pending.has(item) &&
        item.file === file &&
        item.selector === selector &&
        item.property === decl.prop &&
        item.value === decl.value,
    )
    if (
      match &&
      ['owner', 'reason', 'test'].every(
        (key) => typeof match[key] === 'string' && match[key].trim(),
      )
    ) {
      pending.delete(match)
      return
    }
    issues.push({
      file,
      line: decl.source.start.line,
      rule: 'private-role',
      fix,
      selector,
      property: decl.prop,
      value: decl.value,
    })
  })
  for (const item of pending)
    issues.push({
      file: item.file,
      rule: 'invalid-exception',
      fix: 'Remove stale exceptions or supply an owner, reason and regression test.',
      selector: item.selector,
    })
  return { inventory, issues }
}

// Source lines move during formatting. Match declarations by meaning and consume duplicates once.
export function compareStyles(before, after) {
  const remaining = new Map()
  const added = []
  for (const [index, report] of [before, after].entries()) {
    for (const { file, owner, findings } of report.files) {
      for (const { line, selector, property, value, flags } of findings) {
        for (const flag of flags) {
          const key = JSON.stringify([file, selector, property, value, flag])
          const count = remaining.get(key) ?? 0
          if (index === 0) remaining.set(key, count + 1)
          else if (count) remaining.set(key, count - 1)
          else added.push({ file, line, owner, flag, selector, property, value })
        }
      }
    }
  }
  return added
}
