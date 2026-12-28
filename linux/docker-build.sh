#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repository_root="$(cd -- "${script_dir}/.." && pwd)"
image="${JXQY_DOCKER_IMAGE:-jxqy-linux-builder:ubuntu22.04}"
build_jobs="${JXQY_BUILD_JOBS:-4}"

usage()
{
    echo "Usage: bash linux/docker-build.sh [--tests|--unit-tests|--shell]"
}
if (( $# > 1 )); then
    usage >&2
    exit 2
fi
case "${1:-}" in
    ""|--tests|--unit-tests|--shell) ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac
if [[ ! "${build_jobs}" =~ ^[1-9][0-9]*$ ]]; then
    echo "JXQY_BUILD_JOBS must be a positive integer." >&2
    exit 2
fi
assets_directory=""
assets_setting="${JXQY_ASSETS_DIR-}"
if [[ -z "${JXQY_ASSETS_DIR+x}" && -f "${script_dir}/docker-assets.local" ]]; then
    assets_setting="$(<"${script_dir}/docker-assets.local")"
    assets_setting="${assets_setting%$'\r'}"
fi
if [[ -n "${assets_setting}" ]]; then
    if [[ ! -d "${assets_setting}" || ! -f "${assets_setting}/resources.ini" ]]; then
        echo "The asset path in JXQY_ASSETS_DIR or linux/docker-assets.local must name a directory containing resources.ini." >&2
        exit 2
    fi
    assets_directory="$(cd -- "${assets_setting}" && pwd)"
fi
if ! command -v docker >/dev/null 2>&1; then
    echo "Docker is required. The compiler and development packages run inside the image." >&2
    exit 1
fi

docker build --tag "${image}" --file "${script_dir}/Dockerfile" "${script_dir}"

run_arguments=(
    --rm
    --user "${SUDO_UID:-$(id -u)}:${SUDO_GID:-$(id -g)}"
    --volume "${repository_root}:/workspace:z"
    --workdir /workspace
    --env "JXQY_BUILD_JOBS=${build_jobs}"
    --env "JXQY_ASSETS_SOURCE=${assets_directory:-${repository_root}/assets}"
)
if [[ -n "${assets_directory}" ]]; then
    run_arguments+=(--volume "${assets_directory}:/workspace/assets:ro,z")
fi
if [[ "${1:-}" == --shell ]]; then
    run_arguments+=(-i)
    if [[ -t 0 && -t 1 ]]; then
        run_arguments+=(-t)
    fi
fi
exec docker run "${run_arguments[@]}" "${image}" "$@"
