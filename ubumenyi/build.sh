#!/usr/bin/env bash
# What Render runs at every deploy (see render.yaml).
set -o errexit

if [ -z "$DATABASE_URL" ]; then
  echo "DATABASE_URL is empty. Without a database, every account is erased at each restart."
  exit 1
fi

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_content --only-if-empty
python manage.py seed_examples
python manage.py ensure_owner
