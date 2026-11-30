#!/usr/bin/env bash
# Perbarui IP subdomain DuckDNS. Pasang di cron:  */10 * * * * /opt/echomirror/duckdns.sh
# Isi DUCKDNS_DOMAIN (tanpa .duckdns.org) dan DUCKDNS_TOKEN di /etc/echomirror-duckdns.env
set -euo pipefail
# shellcheck disable=SC1091
source /etc/echomirror-duckdns.env
curl -fsS "https://www.duckdns.org/update?domains=${DUCKDNS_DOMAIN}&token=${DUCKDNS_TOKEN}&ip=" -o /dev/null
