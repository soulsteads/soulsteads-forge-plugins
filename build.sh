#!/usr/bin/env bash
# This repository currently contains the collection documentation, not plugins.
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$ROOT/vendor/soulsteads-build/build-common.sh"
platform_build_parse "$@"
if [[ "$PLATFORM_BUILD_HELP" == 1 ]]; then
    printf '%s\n' 'Usage: ./build.sh [--help]' \
        'Validate the collection documentation and legal files. No plugin is installable yet; --install-dir is unsupported.'
    exit 0
fi
if [[ -n "$PLATFORM_BUILD_INSTALL_DIR" ]]; then
    printf '%s\n' 'No installable plugin artifact is defined in this collection; --install-dir is unsupported.' >&2
    exit 1
fi
# Verify the separately reviewed source-only build bundle before validating docs.
(cd "$ROOT"
 printf '%s  %s\n' '63f909549c59d375affb37ab40a3cf3dc72198af565256afda91589af4079866' 'vendor/soulsteads-build.sha256' | shasum -a 256 -c -
 cd vendor && shasum -a 256 -c soulsteads-build.sha256)
for path in "$ROOT/README.md" "$ROOT/LICENSE" "$ROOT/NOTICE"; do
    if [[ ! -f "$path" || -L "$path" || ! -s "$path" ]]; then
        printf '%s\n' 'The collection needs a regular, nonempty README.md, LICENSE and NOTICE.' >&2
        exit 1
    fi
done
if ! grep -q '^# ' "$ROOT/README.md"; then
    printf '%s\n' 'README.md needs a collection title.' >&2
    exit 1
fi
printf '%s\n' 'Collection documentation and legal files validated. No plugin artifact to compile or install.'
