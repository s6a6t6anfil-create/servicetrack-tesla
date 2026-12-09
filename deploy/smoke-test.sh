#!/bin/sh
set -eu

url="http://127.0.0.1:${HTTP_PORT:-8187}"
curl --fail --silent --show-error "$url/healthz/"
printf '\n'
curl --fail --silent --show-error "$url/accounts/login/" | grep -Fq 'ServiceTrack'
curl --fail --silent --show-error "$url/static/app.css" -o /dev/null
docker compose exec -T web sh -c 'test "$(id -u)" != "0"'
docker compose exec -T web python manage.py check
docker compose exec -T web python manage.py makemigrations --check --dry-run
docker compose exec -T web python manage.py test workshop
docker compose restart web
docker compose up --wait --wait-timeout 90
curl --fail --silent --show-error "$url/healthz/"
printf '\n'
