#!/bin/sh
set -e
cd /app

mkdir -p /data
export DB_PATH="${DB_PATH:-/data/mediacenter.db}"

python -c "from server.db import init_db; init_db()"
gunicorn server.app:app \
  --bind 127.0.0.1:5000 \
  --workers 2 \
  --threads 4 \
  --timeout 60 \
  --daemon \
  --pid /tmp/gunicorn.pid \
  --access-logfile - \
  --error-logfile -

exec nginx -g 'daemon off;'
