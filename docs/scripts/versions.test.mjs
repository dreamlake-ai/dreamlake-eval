import assert from 'node:assert/strict'
import { test } from 'node:test'
import { addVersion, problems, snapshotUrl } from './versions.mjs'

const menu = {
  current: '0.1.1',
  aliases: { latest: 'https://eval.dreamlake.ai' },
  versions: [{ version: '0.1.1', url: snapshotUrl('0.1.1'), date: '2026-11-27' }],
}

test('a new version comes first and old ones stay as they are', () => {
  const next = addVersion(menu, '0.2.0', '2026-12-26')
  assert.deepEqual(next.versions.map((entry) => entry.version), ['0.2.0', '0.1.1'])
  assert.equal(next.versions[0].url, 'https://v0-2-0--dreamlake-eval.netlify.app')
  assert.deepEqual(next.versions[1], menu.versions[0])
  assert.deepEqual(problems(next, '0.2.0'), [])
  assert.deepEqual(addVersion(next, '0.2.0', '2027-01-01'), next)
})

test('mistakes are found', () => {
  assert.match(problems(menu, '0.2.0')[0], /pnpm set-version 0\.2\.0/)
  const wrong = { ...menu, versions: [{ ...menu.versions[0], url: 'https://example.org' }, menu.versions[0]] }
  assert.equal(problems(wrong, '0.1.1').length, 2)
  assert.throws(() => snapshotUrl('main'))
})
