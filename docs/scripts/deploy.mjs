// Publish the docs by pushing branches. Netlify builds them; no Netlify key is needed here.
//   pnpm run deploy     update https://eval.dreamlake.ai
//   pnpm run release    also keep this version for good, at its own address
import { execFileSync } from 'node:child_process'
import { setTimeout as sleep } from 'node:timers/promises'
import { docs, live, liveBranch, problems, read, snapshotUrl } from './versions.mjs'

const git = (...args) => execFileSync('git', args, { cwd: docs, encoding: 'utf8' }).trim()
const stop = (message) => {
  console.error(message)
  process.exit(1)
}
const release = process.argv.includes('--release')
const { version } = read('package.json')

if (git('status', '--porcelain')) stop('Commit or discard your changes first')
git('fetch', '--quiet', 'origin')
const head = git('rev-parse', 'HEAD')
try {
  git('merge-base', '--is-ancestor', head, 'origin/main')
} catch {
  stop('This commit is not on main. Merge it first')
}
const found = problems(read('public/versions.json'), version)
if (found.length) stop(found.join('\n'))

const remote = (branch) => git('ls-remote', 'origin', `refs/heads/${branch}`).split(/\s/)[0]

/** Wait until Netlify serves this commit, with a version menu that other addresses can read. */
async function served(origin) {
  console.log(`Waiting for ${origin}`)
  for (const end = Date.now() + 10 * 60_000; Date.now() < end; await sleep(5000)) {
    try {
      const [build, menu] = await Promise.all(
        ['release.json', 'versions.json'].map((file) =>
          fetch(`${origin}/${file}?at=${Date.now()}`, { signal: AbortSignal.timeout(10_000) }),
        ),
      )
      if (!build.ok || !menu.ok || (await build.json()).revision !== head) continue
      if (menu.headers.get('access-control-allow-origin') !== '*') stop(`${origin}/versions.json cannot be read by the old versions`)
      if ((await menu.json()).current !== version) stop(`${origin}/versions.json does not start with ${version}`)
      return
    } catch {
      // Not built yet.
    }
  }
  stop(`${origin} does not serve ${head.slice(0, 8)} after 10 minutes. Look at the deploys of dreamlake-eval in Netlify`)
}

if (release) {
  const branch = `v${version}`
  const existing = remote(branch)
  if (existing && existing !== head)
    stop(`${version} is already published from ${existing.slice(0, 8)} and does not change. For a fix to the live site: pnpm run deploy`)
  // The empty lease: the push fails if the branch appeared in the meantime.
  if (!existing) git('push', `--force-with-lease=refs/heads/${branch}:`, 'origin', `${head}:refs/heads/${branch}`)
  await served(snapshotUrl(version))
} else if (!remote(`v${version}`)) {
  stop(`${version} has no page of its own yet. Run: pnpm run release`)
}

// Without --force: the live site only moves forward.
if (remote(liveBranch) !== head) git('push', 'origin', `${head}:refs/heads/${liveBranch}`)
await served(live)
console.log(`${live} serves ${version} from ${head.slice(0, 8)}`)
