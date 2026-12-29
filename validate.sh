#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

git diff --check
git diff --cached --check
bash -n validate.sh
test -s LICENSE
grep -q '^# ' README.md
if [[ -x ./build.sh ]]; then ./build.sh; fi
