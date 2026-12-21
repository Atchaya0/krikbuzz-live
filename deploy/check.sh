#!/bin/sh
set -eu
cd "$(dirname "$0")"
host=${1:?HTTPS hostname required}
curl --fail --silent --show-error "https://$host/api/ready"
printf '\n'
