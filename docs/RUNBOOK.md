# Publish the docs

The site is <https://eval.dreamlake.ai>. Publishing means pushing a branch: Netlify builds it. You need push access to this repository, and no Netlify key.

| Branch | Where it is served | Does it change? |
| --- | --- | --- |
| `main` | Nowhere | Yes. Merging does not publish |
| `netlify-production` | <https://eval.dreamlake.ai> | Yes, it moves forward with `main` |
| `v0.2.0` | <https://v0-2-0--dreamlake-eval.netlify.app> | Never |

The version menu in the top bar lists the versions in `public/versions.json`. Old versions read that list from the live site, so they also show newer versions.

## Fix or add a page

1. Merge the change to `main`.
2. Check out that commit, and in `docs/` run:

   ```sh
   pnpm install --frozen-lockfile
   pnpm run deploy
   ```

The command pushes the commit, waits until the live site serves it, and checks the menu. Pages of old versions stay as they were.

## Publish a new version

The docs have the version number of the `dreamlake-eval` package.

1. In the pull request that changes the package version, run this in `docs/` and commit the two files it changes:

   ```sh
   pnpm set-version 0.3.0
   ```

2. Merge it, and publish the package to PyPI first. The docs describe that version.
3. Check out the merged commit, and in `docs/` run:

   ```sh
   pnpm install --frozen-lockfile
   pnpm run release
   ```

This pushes the branch `v0.3.0`, waits for its own address, and then updates the live site. You can run it again if it stops halfway.

Write `pnpm run deploy`, not `pnpm deploy`, which is another command of pnpm.

## Check it

- Open <https://eval.dreamlake.ai>, open the menu next to **eval**, and choose an older version. The badge there shows the older number, and the menu still lists the newest.
- <https://eval.dreamlake.ai/release.json> shows the version and commit that are live.
- `pnpm check:versions` checks the files. It also runs on every pull request.

## Go back

Merge a revert to `main` and run `pnpm run deploy`. In an emergency, open the deploys of `dreamlake-eval` in Netlify, choose an earlier one and select **Publish deploy**. Then fix `main`, because the next deploy replaces it.

## Rules

- Never push to a `v…` branch again, and never delete one. Readers link to it.
- Never force-push `netlify-production`.

## Netlify settings

These are set once, on the site `dreamlake-eval` (ID `43133682-8e38-44a4-8592-a8c8f6c7c9be`):

| Setting | Value |
| --- | --- |
| Repository | `dreamlake-ai/dreamlake-eval` |
| Production branch | `netlify-production` |
| Branch deploys | Only the branches `v*` |
| Build settings | From `netlify.toml` in this repository |

Netlify keeps the newest deploy of each branch, so an old version stays online as long as its branch exists.
