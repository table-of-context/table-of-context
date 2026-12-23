import { glob, readFile } from 'node:fs/promises'
import path from 'node:path'
import postcss from 'postcss'
import html from 'postcss-html'

// Separate deliberate palette and workspace definitions from their consumers.
function ownership(file) {
  if (
    [
      'src/styles/tokens.css',
      'src/styles/themes.css',
      'src/styles/branding-presets.css',
      'src/components/application/WelcomePage.vue',
    ].includes(file)
  )
    return 'foundation'
  if (file.startsWith('src/styles/') || file.startsWith('src/components/shared/')) return 'shared'
  return 'feature'
}

// Count each declaration once per category, even in a four-sided shorthand.
function categories({ prop, value, parent }, roles) {
  const flags = []
  if (prop === 'font-size' && /^(?:\d*\.)?\d+(?:px|rem|em)$/i.test(value))
    flags.push('literal-font-size')
  if (
    /^(?:(?:padding|margin)(?:-\w+)*|(?:row-|column-)?gap)$/.test(prop) &&
    value
      .replace(/\([^()]*\)/g, '')
      .split(/\s+/)
      .some((part) => /^(?:\d*\.)?\d+px$/i.test(part) && parseFloat(part) > 0)
  )
    flags.push('pixel-spacing')
  if (/^(?:min-)?height$/.test(prop) && /^4[02468]px$/i.test(value))
    flags.push('control-height-range')
  // Exclude fragment identifiers in SVG URLs and quoted content from color evidence.
  const css = value.replace(/url\([^)]*\)|"[^"]*"|'[^']*'/gi, '')
  if (/#(?:[\da-f]{3,4}|[\da-f]{6}|[\da-f]{8})\b/i.test(css)) flags.push('hex-color')
  if (/var\(\s*--brand-/.test(css)) flags.push('brand-reference')
  if (roles.has(prop)) flags.push('role-declaration')
  if (
    parent.selector?.includes(':deep(') &&
    /^(?:font(?:-.*)?|line-height|color|padding.*|margin.*|(?:row-|column-)?gap|(?:min-)?height)$/.test(
      prop,
    )
  )
    flags.push('deep-override')
  return flags
}

// Retain original source coordinates for scoped styles, inline styles and imported CSS.
export function inspectStyles(file, source, roles, reviewDeclaration) {
  const sheet = file.endsWith('.vue')
    ? html.parse(source, { from: file })
    : postcss.parse(source, { from: file })
  const findings = []
  sheet.walkDecls((declaration) => {
    reviewDeclaration?.(file, declaration)
    const flags = categories(declaration, roles)
    if (!flags.length) return
    const { prop, value, parent, source } = declaration
    findings.push({
      line: source.start.line,
      selector: parent.selector ?? parent.name ?? '(inline)',
      property: prop,
      value,
      flags,
    })
  })
  return { file, owner: ownership(file), findings }
}

// Show the breadth of each review queue as well as the volume of declarations.
export function summarize(files) {
  const counts = {}
  for (const { owner, findings } of files) {
    const seen = new Set()
    for (const { flags } of findings) {
      for (const flag of flags) {
        counts[flag] ??= {}
        const count = (counts[flag][owner] ??= { declarations: 0, files: 0 })
        count.declarations++
        if (!seen.has(flag)) count.files++
        seen.add(flag)
      }
    }
  }
  return counts
}

// Read local files, including untracked components, in deterministic report order.
export async function designSources(root) {
  const paths = []
  for await (const file of glob('src/**/*.{vue,css}', { cwd: root }))
    paths.push(file.replaceAll(path.sep, '/'))
  const sources = new Map()
  for (const file of paths.sort()) sources.set(file, await readFile(path.join(root, file), 'utf8'))
  return sources
}

// Resolve each revision's own token vocabulary before checking local redefinitions.
export function inspectInventory(sources, reviewDeclaration) {
  const roles = new Set()
  for (const file of ['src/styles/tokens.css', 'src/styles/themes.css']) {
    postcss.parse(sources.get(file) ?? '').walkDecls(/^--/, ({ prop }) => roles.add(prop))
  }
  const files = []
  for (const [file, source] of sources) {
    const report = inspectStyles(file, source, roles, reviewDeclaration)
    if (report.findings.length) files.push(report)
  }
  return { scannedFiles: sources.size, counts: summarize(files), files }
}

// Keep the existing audit independent of Git and enforcement.
export async function designInventory(root) {
  return inspectInventory(await designSources(root))
}
