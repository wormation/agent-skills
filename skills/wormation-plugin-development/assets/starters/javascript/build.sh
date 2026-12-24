#!/bin/sh
set -eu
# The first build creates the lockfile. Commit it.
if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi
wit=$(node --input-type=module -e 'import { witV3Path } from "@wormation/plugin-sdk/build"; console.log(witV3Path)')
mkdir -p target
node_modules/.bin/esbuild guest.js --bundle --format=esm '--external:wormation:*' --outfile=target/guest.js
node_modules/.bin/jco componentize target/guest.js --wit "$wit" --world-name plugin-v3 --disable all -o plugin.wasm
