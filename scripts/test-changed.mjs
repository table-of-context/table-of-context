// Advisory local targeting only. The merge gate always runs the complete suites.
import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'

function git(...args) {
  return execFileSync('git', args, { encoding: 'utf8' }).split('\0').filter(Boolean)
}

function run(cmd, ...args) {
  console.log(cmd, ...args)
  if (process.argv.includes('--list')) return
  const result = spawnSync(cmd, args, { stdio: 'inherit' })
  if (result.status !== 0) process.exit(result.status ?? 1)
}

const base = process.env.TOC_BASE
const changes = new Set([
  ...git('diff', '--name-only', '--no-renames', '-z', 'HEAD', '--'),
  ...git('ls-files', '--others', '--exclude-standard', '-z'),
  ...(base
    ? git('diff', '--name-only', '--no-renames', '-z', '--end-of-options', base + '...HEAD', '--')
    : []),
])
const server = new Set()
const browser = new Set()
const client = new Set()
let full = false
let allClient = false
let allBrowser = false
for (const path of changes) {
  if (path.endsWith('.md') || path.startsWith('docs/')) continue
  if (!existsSync(path)) {
    full = true
    break
  }
  if (/^server\/tests\/(.*\/)?test_[^/]+\.py$/.test(path)) {
    server.add(path.slice(7))
    continue
  }
  const area = path.match(/^server\/app\/([^/]+)\//)?.[1]
  if (
    area &&
    !['core', 'authorization', 'audit', 'shared'].includes(area) &&
    existsSync('server/tests/' + area)
  ) {
    server.add('tests/' + area)
    continue
  }
  if (/^client\/e2e\/.*\.spec\.(mjs|ts)$/.test(path)) {
    browser.add(path.slice(7))
    continue
  }
  if (path.startsWith('client/src/')) {
    if (path.endsWith('.test.ts')) {
      client.add(path.slice(7))
      continue
    }
    const feature = path.match(/^client\/src\/components\/([^/]+)\//)?.[1]
    if (feature && feature !== 'shared' && existsSync('client/e2e/' + feature)) {
      browser.add('e2e/' + feature + '/')
    } else {
      allBrowser = true
    }
    allClient = true
    continue
  }
  full = true
}
if (full) {
  console.log('Shared, deleted or unmapped file. Running the full suite.')
  run('npm', 'run', 'test:full')
} else {
  if (client.size || allClient)
    run('npm', '--prefix', 'client', 'test', '--', ...(allClient ? [] : client))
  if (server.size)
    run(
      'bash',
      'scripts/local.sh',
      'test',
      '--plan',
      'changed',
      ...[...server].filter((path) => ![...server].some((dir) => path.startsWith(dir + '/'))),
    )
  if (allBrowser) run('npm', 'run', 'test:e2e')
  else if (browser.size) run('npm', 'run', 'test:e2e', '--', ...browser)
  if (!server.size && !client.size && !browser.size && !allClient) run('npm', 'run', 'test:fast')
}
