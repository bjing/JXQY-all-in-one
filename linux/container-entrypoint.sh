#!/usr/bin/env bash
set -euo pipefail

if (( $# > 1 )); then
    echo "Usage: jxqy-container-entrypoint [--tests|--unit-tests|--shell]" >&2
    exit 2
fi

if [[ ! -f linux/build.sh ]]; then
    echo "Mount the JXQY checkout at /workspace, or use linux/docker-build.sh." >&2
    exit 2
fi
mkdir -p "${HOME}" "${JXQY_BUILD_ROOT}"

case "${1:-}" in
    --unit-tests)
        cmake -S linux/unit-tests \
            -B "${JXQY_BUILD_ROOT}/unit-tests" -G Ninja \
            -DCMAKE_BUILD_TYPE=Release
        cmake --build "${JXQY_BUILD_ROOT}/unit-tests" \
            --parallel "${JXQY_BUILD_JOBS:-4}"
        exec ctest --test-dir "${JXQY_BUILD_ROOT}/unit-tests" \
            --output-on-failure -V
        ;;
    --shell)
        exec bash
        ;;
    ""|--tests)
        if [[ "${1:-}" == --tests ]]; then
            echo "Full test resource collection: ${JXQY_ASSETS_SOURCE:-/workspace/assets}"
            missing_resources=false
            for resource in \
                resources.ini common \
                jxqy2/game_profile.ini \
                jxqy2/mpc/ui/common/mouse.mpc \
                jxqy2/ini/ui/state/state.menu.ini \
                xjxqy/game_profile.ini yycs/game_profile.ini; do
                if [[ ! -r "assets/${resource}" ]]; then
                    echo "Missing or unreadable test resource: /workspace/assets/${resource}" >&2
                    missing_resources=true
                fi
            done
            if [[ "${missing_resources}" == true ]]; then
                echo "Full tests require game resources. Set JXQY_ASSETS_DIR to your installed game's assets directory." >&2
                echo "Save that directory path in linux/docker-assets.local, then rerun the command." >&2
                echo "Use --unit-tests to run the resource-independent suite." >&2
                exit 2
            fi
        fi
        git submodule update --init --recursive
        exec bash linux/build.sh "$@"
        ;;
    *)
        echo "Usage: jxqy-container-entrypoint [--tests|--unit-tests|--shell]" >&2
        exit 2
        ;;
esac
