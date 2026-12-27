#!/bin/bash
# Makes nginx answer only requests that come through Cloudflare. Run on the server:
#   bash conf/nginx/cloudflare-only.sh
# It edits conf/nginx/http.conf, and puts the old file back if the site stops working.
set -euo pipefail
cd "$(dirname "$0")/../.."

site=${SITE:-https://winterhack.infoseciitr.in/login}
file=conf/nginx/http.conf
backup=${BACKUP:-$HOME/http.conf.before-cloudflare-only}

if grep -q from_cloudflare "$file"; then
  echo "Already set up, nothing changed."
  exit 0
fi
cp "$file" "$backup"

undo() {
  cat "$backup" > "$file"
  docker compose restart nginx
  echo "UNDONE: $1. The old settings are back."
  exit 1
}

# $realip_remote_addr is the address that really connected, even when real_ip_header is used.
# Addresses: https://www.cloudflare.com/ips/
awk '
  { print }
  /^[ \t]*http[ \t]*\{/ && !done {
    done = 1
    print "\n  # Only Cloudflare may connect, see cloudflare-only.sh"
    print "  geo $realip_remote_addr $from_cloudflare {"
    print "    default 0;"
    n = split("173.245.48.0/20 103.21.244.0/22 103.22.200.0/22 103.31.4.0/22 141.101.64.0/18 " \
      "108.162.192.0/18 190.93.240.0/20 188.114.96.0/20 197.234.240.0/22 198.41.128.0/17 " \
      "162.158.0.0/15 104.16.0.0/13 104.24.0.0/14 172.64.0.0/13 131.0.72.0/22 " \
      "2400:cb00::/32 2606:4700::/32 2803:f800::/32 2405:b500::/32 2405:8100::/32 " \
      "2a06:98c0::/29 2c0f:f248::/32", range, " ")
    for (i = 1; i <= n; i++) print "    " range[i] " 1;"
    print "  }"
  }
  /^[ \t]*server[ \t]*\{/ { print "    if ($from_cloudflare = 0) {\n      return 403;\n    }" }
' "$backup" > "$file"

docker compose run --rm --no-deps -T nginx nginx -t || undo "nginx did not accept the new settings"
docker compose restart nginx

for _ in 1 2 3 4 5 6; do
  sleep 2
  code=$(curl -sk -m 10 -o /dev/null -w "%{http_code}" "$site" || true)
  [ "$code" = 200 ] && echo "DONE: the site works through Cloudflare, everyone else gets 403." && exit 0
done
undo "the site answered $code"
