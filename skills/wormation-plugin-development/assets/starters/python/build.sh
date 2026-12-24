#!/bin/sh
set -eu
# The first build creates uv.lock. Commit it.
[ -f uv.lock ] || uv lock
uv run --locked python build.py
