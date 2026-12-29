# Publish releases on GitHub, GitLab or Forgejo

Set up tag-triggered releases that the Wormation Marketplace can find and
install. Creating repositories, tags, tokens and releases needs the user's approval.

## Meet the Marketplace rules

The same rules apply on every forge:

- Tag `v<version>`, matching `version` in the manifest. No build metadata.
- Exactly one asset named `<id>-<version>.wormation-plugin`, at most 33 MiB.
  Other files, such as checksums, need a different extension.
- Repository topic `wormation-plugin`. Keep existing topics.
- The repository is neither archived nor a fork, and the release is not a draft.
- A suffix such as `-rc.1` makes a prerelease, which users must opt in to see.
- Never move a tag or replace an asset. Publish a new version instead.

| | GitHub | GitLab | Forgejo |
|---|---|---|---|
| Shared release workflow | Yes | No, own pipeline | No, own workflow |
| Asset location | Release asset | Generic Package Registry plus a release link | Asset attached to the release |
| Topic setting | About → Topics | Settings → General → Topics | Topics on the repository page |
| Marketplace source | Built in | Administrator adds an instance | Administrator adds an instance |

Private repositories need a read-only credential on the Marketplace instance.

## GitHub

Commit `.github/workflows/release.yml`. The templates already contain it:

```yaml
name: Release Wormation plugin
on:
  push:
    tags: ['v*']
permissions:
  contents: write
jobs:
  release:
    uses: wormation/plugin-release-action/.github/workflows/release.yml@27380dc8b9c828b758380b9efeb2ce707b4b221e # v1.22.0
```

Use the same reviewed commit for the standalone CI action and the reusable
release workflow. [This revision](https://github.com/wormation/plugin-release-action/commit/27380dc8b9c828b758380b9efeb2ce707b4b221e)
uses Wormation 0.78.0 for packing and independent verification, including
`execution-metadata`, public GET lookups, `token_path` for OAuth types,
scoped `choices:<key>` routes and up to four distinct parents per lookup. It also accepts column mapping, OAuth
lookups and plugin-owned OAuth types, which need 0.77.0+ on the whole fleet.
OAuth 1.0a types and lookups shared by several connection types need 0.78.0+.
Packages that pin the retired shared `google` provider fail packing: give
the plugin its own Google credential or keep the older action pin.
JavaScript and Python projects without `wit/node.wit` must commit the WIT
digest in `sdk-wit.sha256`. For protocol 0.3.0 use the `wit-v3` digest.
For `publicHost` routes, upgrade the server, editor and every worker to
Wormation 0.71.0+ before installation. Execution metadata requires 0.73.0+
throughout. Retired `approval` and `signed-response` operations fail packing.
The moving `v1` alias can lag behind a release. The workflow
runs `sh build.sh` and `python3 check.py`, packs, verifies and publishes.
Check the pinned host against every requirement before upgrading.

## Build the bundle on other forges

`plugin-release-action` runs on GitHub only. Elsewhere the build job needs the
language toolchain, Python 3.11+ and a `wormation-server` binary that supports the
manifest. Set `WORMATION_SERVER` to it. Commit this as `release.sh`:

```sh
#!/bin/sh
set -eu
tag="$1"
name=$(python3 -c 'import sys, tomllib
m = tomllib.load(open("manifest.toml", "rb"))
sys.exit("tag does not match manifest") if sys.argv[1] != "v" + m["version"] else print(m["id"] + "-" + m["version"])' "$tag")
sh build.sh
python3 check.py
mkdir -p dist/release
"$WORMATION_SERVER" plugin pack --manifest manifest.toml --component plugin.wasm \
  --output "dist/release/$name.wormation-plugin"
```

For a consumer of a shared provider, add `--provider-manifest provider.toml`.

## GitLab

The link must point to this project's Generic Package Registry and end with the
asset name. Files uploaded elsewhere are ignored.

```yaml
stages: [build, release]

build:
  stage: build
  rules:
    - if: $CI_COMMIT_TAG =~ /^v/
  script:
    - sh release.sh "$CI_COMMIT_TAG"
    - |
      file=$(basename dist/release/*.wormation-plugin)
      version="${CI_COMMIT_TAG#v}"
      url="$CI_API_V4_URL/projects/$CI_PROJECT_ID/packages/generic/${file%-"$version".wormation-plugin}/$version/$file"
      curl --fail --header "JOB-TOKEN: $CI_JOB_TOKEN" --upload-file "dist/release/$file" "$url"
      printf '[{"name":"%s","url":"%s"}]' "$file" "$url" > links.json
  artifacts:
    paths: [links.json]

release:
  stage: release
  image: registry.gitlab.com/gitlab-org/cli:latest
  rules:
    - if: $CI_COMMIT_TAG =~ /^v/
  script:
    - glab release create "$CI_COMMIT_TAG" --name "$CI_COMMIT_TAG" --assets-links="$(cat links.json)"
```

Protect `v*` tags. Wormation does not follow redirects to external object storage
on custom instances, so the registry must serve downloads directly.

## Forgejo

Commit `.forgejo/workflows/release.yml`. Adjust `runs-on` to an available runner:

```yaml
on:
  push:
    tags: ['v*']
jobs:
  release:
    runs-on: docker
    steps:
      - uses: actions/checkout@v4
      - run: sh release.sh "${{ forge.ref_name }}"
      - uses: https://code.forgejo.org/actions/forgejo-release@v2.13.4
        with:
          direction: upload
          release-dir: dist/release
          token: ${{ secrets.RELEASE_TOKEN }}
```

`RELEASE_TOKEN` needs `write:repository`. `dist/release` must contain a single
`.wormation-plugin` file.

## Publish without releases

Alternatively commit the bundle as `dist/plugin.wormation-plugin` before tagging.
An administrator adds the repository under **Private sources → Add Git source**.
This works with any HTTPS Git host and never uses release assets.

## Verify

1. Release a prerelease such as `v1.0.0-rc.1` first and check tag, asset name and count.
2. Test the downloaded bundle with `plugin test` and compare its SHA-256.
3. Ask an administrator to open the repository in the Marketplace, enable
   **Include prereleases** and check **Preview**. Report this as open until done.

CI bundles are unsigned. For tenants that require signatures, sign in a separate
trusted pipeline and never expose the seed to build jobs.

[Marketplace and private sources](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#_marketplace_and_private_sources)
