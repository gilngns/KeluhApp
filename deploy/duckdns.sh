#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source /etc/echomirror-duckdns.env
curl -fsS "https://www.duckdns.org/update?domains=${DUCKDNS_DOMAIN}&token=${DUCKDNS_TOKEN}&ip=" -o /dev/null
