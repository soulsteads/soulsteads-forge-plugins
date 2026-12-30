#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

git diff --check
git diff --cached --check
bash -n validate.sh
bash -n build.sh
./build.sh
python3 -B -m unittest discover -s github-pr-reviewer/tests
python3 -B -m unittest discover -s qa-plan/tests
