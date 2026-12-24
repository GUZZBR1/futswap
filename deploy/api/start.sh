#!/bin/sh
# Créditos, fotos e resultados ficam em artifacts/api, que no Railway precisa ser um volume.
set -eu
dados=/app/artifacts/api
if [ -n "${RAILWAY_ENVIRONMENT_ID:-}" ] && [ "${RAILWAY_VOLUME_MOUNT_PATH:-}" != "$dados" ]; then
  echo "Sem volume em $dados: os créditos se perderiam a cada deploy." >&2
  exit 1
fi
# Publicação manual traz a biblioteca na imagem; a do GitHub usa a cópia que ficou no volume.
if [ -d /app/artifacts/library ]; then
  mkdir -p "$dados/library"
  cp -r /app/artifacts/library/. "$dados/library/"
fi
export VIRAL_LIBRARY_DIR="${VIRAL_LIBRARY_DIR:-$dados/library}"
exec uvicorn api.main:app --host 0.0.0.0 --port "${PORT:-8000}"
