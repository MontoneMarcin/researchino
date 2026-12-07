#!/usr/bin/env bash
# Fingerprint a site: response headers, platform hints in the HTML, and the customer-facing
# hosts that are not linked from the homepage. That last step is consistently the highest-yield
# one in the whole method.
#
#   bin/fingerprint.sh https://www.client.com/ [decks/<slug>]
#
# With a deck folder, the full output is also saved to decks/<slug>/fingerprints/ so an
# observation fact can point at it.
set -uo pipefail
u="${1:?usage: fingerprint.sh URL [deck-folder]}"
deck="${2:-}"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36"

run() {
  echo "════════ $u   ($(date -u +%Y-%m-%dT%H:%MZ))"
  hdr=$(curl -sSIL --max-time 25 -A "$UA" "$u" 2>&1 | tr -d '\r')
  echo "$hdr" | grep -iE "^(HTTP/|server|x-powered-by|x-shopify|x-magento|x-drupal|x-generator|x-varnish|via|cf-ray|set-cookie|location|x-shopid|x-sap|x-aspnet|x-vercel|x-nextjs)" | head -25
  body=$(curl -sSL --max-time 30 -A "$UA" "$u" 2>/dev/null)
  echo "--- size: $(echo -n "$body" | wc -c) bytes"
  echo "$body" | grep -oiE '<meta name="generator"[^>]*>' | head -3
  echo "$body" | grep -oiE '(shopify|magento|shopware|woocommerce|wordpress|wp-content|drupal|typo3|contao|nuxt|next\.js|__NEXT_DATA__|react|vue|angular|sap/commerce|hybris|intershop|oxid|spryker|commercetools|salesforce|sitecore|adobe|kentico|umbraco|craftcms|joomla|prestashop|bigcommerce|shopware6|jtl|plentymarkets|storyblok|contentful|contentstack|algolia|elasticsearch|akamai|cloudflare|fastly|imgix|cloudinary|keycloak|gigya|odoo|pimcore)' | tr 'A-Z' 'a-z' | sort | uniq -c | sort -rn | head -18
  echo "--- title/lang:"
  echo "$body" | grep -oiE '<title>[^<]{0,120}</title>|<html[^>]{0,80}>' | head -3

  host=$(echo "$u" | sed -E 's#^https?://##; s#/.*$##; s#^www\.##')
  echo "--- unlinked surfaces on $host (a status line means the host exists):"
  for h in shop store parts my portal service customer webshop b2b partner dealer login account order; do
    line=$(curl -sSI --max-time 10 -A "$UA" "https://${h}.${host}/" 2>/dev/null | tr -d '\r' | grep -iE "^(HTTP/|location)" | head -2 | tr '\n' ' ')
    [ -n "$line" ] && echo "  ${h}.${host}  $line"
  done
}

if [ -n "$deck" ]; then
  mkdir -p "$deck/fingerprints"
  f="$deck/fingerprints/$(echo "$u" | sed -E 's#^https?://##; s#[^A-Za-z0-9.]+#_#g').txt"
  run | tee "$f"
  echo "saved to $f"
else
  run
fi
