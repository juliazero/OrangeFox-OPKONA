#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]] || exit 1
for d in /usr/local/lib/android /usr/share/dotnet /opt/hostedtoolcache/CodeQL /opt/ghc /usr/local/.ghcup /usr/local/share/boost; do
    [[ -d "$d" ]] || continue
    sudo rm -rf -- "$d"
done
sudo docker system prune -af || true
df -h "$HOME"
