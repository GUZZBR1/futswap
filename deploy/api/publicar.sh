#!/bin/sh
# Publica a API no Railway. Envia só o necessário: nenhum .env, e inclui a biblioteca
# de clipes, que o .gitignore deixaria de fora. Rode em uma pasta já ligada ao projeto.
set -eu
raiz=$(cd "$(dirname "$0")/../.." && pwd)
if ! ls "$raiz"/artifacts/library/*.mp4 >/dev/null 2>&1; then
  echo "artifacts/library sem clipes: gere com 'python -m harness.library' antes de publicar." >&2
  exit 1
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/artifacts" "$tmp/deploy"
cp -r "$raiz/pyproject.toml" "$raiz/uv.lock" "$raiz/api" "$raiz/harness" "$raiz/workers" "$raiz/assets" "$tmp/"
cp -r "$raiz/artifacts/library" "$tmp/artifacts/"
cp -r "$raiz/deploy/api" "$tmp/deploy/"
cp "$raiz/deploy/api/Dockerfile" "$tmp/Dockerfile"
find "$tmp" \( -name __pycache__ -o -name '.env*' \) -prune -exec rm -rf {} +
npx --yes @railway/cli@latest up "$tmp" --path-as-root --detach "$@"
