#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

rm -rf build dist
mkdir -p build dist

python3 -m pip install \
  --quiet \
  --target build \
  --platform manylinux2014_aarch64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  -r requirements.txt

cp handler.py build/
cp ../schema/order_payload.schema.json build/
cp ../extraction/prompt.md build/

(cd build && zip -qr ../dist/identify.zip .)
echo "built dist/identify.zip ($(du -h dist/identify.zip | cut -f1))"
