// The version menu of the site. Each version is a branch `v<x.y.z>`, which Netlify serves
// at https://v<x-y-z>--dreamlake-eval.netlify.app.
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

export const docs = fileURLToPath(new URL('../', import.meta.url))
export const live = 'https://eval.dreamlake.ai'
export const liveBranch = 'netlify-production'
export const read = (path) => JSON.parse(readFileSync(docs + path, 'utf8'))

export function snapshotUrl(version) {
  if (!/^\d+\.\d+\.\d+$/.test(version)) throw new Error(`Expected a version such as 0.2.0, not ${version}`)
  return `https://v${version.replaceAll('.', '-')}--dreamlake-eval.netlify.app`
}

/** Put a version first in the menu. A version that is already there keeps its date. */
export function addVersion(menu, version, date) {
  const known = menu.versions.find((entry) => entry.version === version)
  const entry = known ?? { version, url: snapshotUrl(version), date }
  return { ...menu, current: version, versions: [entry, ...menu.versions.filter((other) => other !== known)] }
}

/** Return what is wrong with the menu, or an empty list. */
export function problems(menu, version) {
  const found = []
  if (menu.current !== version || menu.versions[0]?.version !== version)
    found.push(`The docs are ${version}, but the menu starts with ${menu.versions[0]?.version}. Run: pnpm set-version ${version}`)
  if (menu.aliases?.latest !== live) found.push(`"latest" must be ${live}`)
  for (const { version: name, url, date } of menu.versions) {
    if (url !== snapshotUrl(name)) found.push(`${name} must link to ${snapshotUrl(name)}`)
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) found.push(`${name} needs a date`)
  }
  if (new Set(menu.versions.map((entry) => entry.version)).size !== menu.versions.length)
    found.push('A version is listed twice')
  return found
}

// `node scripts/versions.mjs`: check the files. `node scripts/versions.mjs 0.3.0`: start a version.
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { writeFileSync } = await import('node:fs')
  const save = (path, value) => writeFileSync(docs + path, JSON.stringify(value, null, 2) + '\n')
  const version = process.argv[2]
  if (version) {
    save('public/versions.json', addVersion(read('public/versions.json'), version, new Date().toISOString().slice(0, 10)))
    save('package.json', { ...read('package.json'), version })
  }
  const found = problems(read('public/versions.json'), read('package.json').version)
  if (found.length) {
    console.error(found.join('\n'))
    process.exit(1)
  }
  console.log(`The version menu is correct: ${read('public/versions.json').versions.map((entry) => entry.version).join(', ')}`)
}
