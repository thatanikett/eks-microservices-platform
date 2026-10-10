#!/bin/sh

set -e

BASE_DIR=/usr/share/nginx/html

if [ -n "$1" ]; then
    exec "$@"
fi

# Ensure eum.html is empty so index.html SSI inclusion doesn't fail
if [ -f "$BASE_DIR/empty.html" ]; then
    cp "$BASE_DIR/empty.html" "$BASE_DIR/eum.html"
else
    touch "$BASE_DIR/eum.html"
fi
chmod 644 "$BASE_DIR/eum.html" 2>/dev/null || true

# Apply environment variables to default.conf
envsubst '${CATALOGUE_HOST} ${USER_HOST} ${CART_HOST} ${SHIPPING_HOST} ${PAYMENT_HOST} ${RATINGS_HOST}' < /etc/nginx/conf.d/default.conf.template > /etc/nginx/conf.d/default.conf

exec nginx -g "daemon off;"
