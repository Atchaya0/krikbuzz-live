#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose --env-file .env -f compose.vm.yml up -d --build
docker compose --env-file .env -f compose.vm.yml ps
