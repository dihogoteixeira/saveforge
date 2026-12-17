#!/usr/bin/env bash
# Creates (or reuses) the Cloudflare tunnel for SaveForge, routes the editor's hostname to the cluster Service, points the
# DNS at the tunnel and at GitHub Pages, and stores the tunnel token in the cluster. Free plan only: one-level hostnames.
# Needs CLOUDFLARE_API_TOKEN (Account: Cloudflare Tunnel edit, Zone: DNS edit) and CLOUDFLARE_ACCOUNT_ID in the
# environment, and kubectl pointing at the cluster. Prints no secret. Safe to run again.
set -euo pipefail

ZONE_NAME="${ZONE_NAME:-slashicorp.com.br}"
TUNNEL_NAME="${TUNNEL_NAME:-saveforge}"
APP_HOST="${APP_HOST:-saveforge-app.slashicorp.com.br}"
SITE_HOST="${SITE_HOST:-saveforge.slashicorp.com.br}"
PAGES_TARGET="${PAGES_TARGET:-dihogoteixeira.github.io}"
SERVICE="${SERVICE:-http://saveforge.saveforge.svc.cluster.local:7283}"
API=https://api.cloudflare.com/client/v4
: "${CLOUDFLARE_API_TOKEN:?set CLOUDFLARE_API_TOKEN}" "${CLOUDFLARE_ACCOUNT_ID:?set CLOUDFLARE_ACCOUNT_ID}"

cf() {  # method path [json] -> the "result" of a successful answer; stops on an error
  local out
  out=$(curl -sS -X "$1" "$API$2" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H 'Content-Type: application/json' ${3:+--data "$3"})
  python3 -c 'import json,sys
d=json.loads(sys.argv[1])
if not d.get("success"): sys.exit("cloudflare: %s" % d.get("errors"))
print(json.dumps(d.get("result")))' "$out"
}
field() { python3 -c 'import json,sys; v=json.load(sys.stdin); print((v[0] if isinstance(v, list) else v or {}).get(sys.argv[1], "") if v else "")' "$1"; }

ACC="accounts/$CLOUDFLARE_ACCOUNT_ID"
ZONE=$(cf GET "/zones?name=$ZONE_NAME" | field id)
[ -n "$ZONE" ] || { echo "zone $ZONE_NAME not found"; exit 1; }

TUNNEL=$(cf GET "/$ACC/cfd_tunnel?name=$TUNNEL_NAME&is_deleted=false" | field id)
if [ -z "$TUNNEL" ]; then
  TUNNEL=$(cf POST "/$ACC/cfd_tunnel" "{\"name\":\"$TUNNEL_NAME\",\"config_src\":\"cloudflare\"}" | field id)
  echo "tunnel $TUNNEL_NAME created"
else
  echo "tunnel $TUNNEL_NAME exists"
fi

cf PUT "/$ACC/cfd_tunnel/$TUNNEL/configurations" \
  "{\"config\":{\"ingress\":[{\"hostname\":\"$APP_HOST\",\"service\":\"$SERVICE\"},{\"service\":\"http_status:404\"}]}}" >/dev/null
echo "route $APP_HOST -> $SERVICE"

dns() {  # name target proxied
  local id body
  id=$(cf GET "/zones/$ZONE/dns_records?name=$1" | field id)
  body="{\"type\":\"CNAME\",\"name\":\"$1\",\"content\":\"$2\",\"proxied\":$3,\"comment\":\"SaveForge\"}"
  if [ -n "$id" ]; then cf PUT "/zones/$ZONE/dns_records/$id" "$body" >/dev/null; else cf POST "/zones/$ZONE/dns_records" "$body" >/dev/null; fi
  echo "dns $1 -> $2 (proxied $3)"
}
dns "$APP_HOST" "$TUNNEL.cfargotunnel.com" true
dns "$SITE_HOST" "$PAGES_TARGET" false          # GitHub Pages issues its own certificate: DNS only

cf GET "/$ACC/cfd_tunnel/$TUNNEL/token" | python3 -c 'import json,sys; print(json.load(sys.stdin), end="")' \
  | kubectl -n saveforge create secret generic cloudflared --from-file=token=/dev/stdin --dry-run=client -o yaml \
  | kubectl apply -f - >/dev/null
kubectl -n saveforge rollout restart deployment/cloudflared >/dev/null
echo "tunnel token stored in secret saveforge/cloudflared; cloudflared restarted"
