#!/bin/bash
# Install compose files to ~/docker/compose/mediacenter-pwa
set -e

TARGET="${1:-$HOME/docker/compose/mediacenter-pwa}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo ">>> Target: $TARGET"
echo ">>> Project: $PROJECT_ROOT"

mkdir -p "$TARGET/data"

VOL_DATA="./data:/data"
VOL_LOGOS=""
VOL_POSTERS=""
[ -d "$PROJECT_ROOT/logos" ] && VOL_LOGOS="      - ${PROJECT_ROOT}/logos:/usr/share/nginx/html/logos:ro"
[ -d "$PROJECT_ROOT/posters" ] && VOL_POSTERS="      - ${PROJECT_ROOT}/posters:/usr/share/nginx/html/posters:ro"

cat > "$TARGET/docker-compose.yml" << EOF
services:
  mediacenter-pwa:
    build:
      context: ${PROJECT_ROOT}
      dockerfile: Dockerfile
    image: mediacenter-pwa:latest
    container_name: mediacenter-pwa
    ports:
      - "8888:8888"
    volumes:
      - ${VOL_DATA}
${VOL_LOGOS}
${VOL_POSTERS}
    environment:
      DB_PATH: /data/mediacenter.db
    restart: unless-stopped
EOF

echo "data/" > "$TARGET/.gitignore"

echo ""
echo "Done. Next steps:"
echo "  cd $TARGET"
echo "  docker compose down 2>/dev/null || true"
echo "  docker compose up -d --build"
