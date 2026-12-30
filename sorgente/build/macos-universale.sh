#!/usr/bin/env bash
# Componenti universali (Apple Silicon + Intel) per macOS, nella cartella indicata.
# Uso: PYTHON=python3.12 build/macos-universale.sh CARTELLA   (dalla cartella sorgente/)
#
# PySide6 è già universale. cffi esce in due file separati e cryptography, dalla 49, esce solo per
# Apple Silicon: la parte Intel si compila qui dal codice ufficiale, della stessa versione e con lo
# stesso OpenSSL. Non si usa la 48, l'ultima universale, perché ha vulnerabilità note (policy 10).
set -euo pipefail

PY=${PYTHON:-python3}
VEND=$1
OPENSSL=4.1.1
OPENSSL_SHA256=cb6a1080edd2f71fd0cf785d57df479fe67998aa166151f407cb50e50db8fc62
export MACOSX_DEPLOYMENT_TARGET=11.0

LAVORO=$(mktemp -d)
trap 'rm -rf "$LAVORO"' EXIT
CPU=$(sysctl -n hw.ncpu)

versione() { basename "$VEND/$1"-*.dist-info .dist-info | sed "s/^$1-//"; }

echo "== Componenti per Apple Silicon e universali"
"$PY" -m pip install -q --target "$VEND" --only-binary=:all: --python-version 3.12 --implementation cp \
  --platform macosx_14_0_arm64 --platform macosx_14_0_universal2 -r requirements.txt
CFFI=$(versione cffi)
CRYPTO=$(versione cryptography)

echo "== cffi $CFFI per Intel"
"$PY" -m pip install -q --target "$LAVORO/intel" --no-deps --only-binary=:all: --python-version 3.12 \
  --implementation cp --platform macosx_14_0_x86_64 "cffi==$CFFI"

echo "== OpenSSL $OPENSSL per Intel"
curl -fsSL --retry 3 -o "$LAVORO/openssl.tar.gz" \
  "https://github.com/openssl/openssl/releases/download/openssl-$OPENSSL/openssl-$OPENSSL.tar.gz"
echo "$OPENSSL_SHA256  $LAVORO/openssl.tar.gz" | shasum -a 256 -c -
tar -xzf "$LAVORO/openssl.tar.gz" -C "$LAVORO"
(
  cd "$LAVORO/openssl-$OPENSSL"
  ./Configure darwin64-x86_64-cc no-shared no-module no-comp no-apps no-docs no-tests no-atexit \
    --prefix="$LAVORO/ossl" --libdir=lib > /dev/null
  make -s -j"$CPU" > /dev/null
  make -s install_sw > /dev/null
)

echo "== cryptography $CRYPTO per Intel"
rustup target add x86_64-apple-darwin
CARGO_BUILD_TARGET=x86_64-apple-darwin ARCHFLAGS="-arch x86_64" \
  OPENSSL_DIR="$LAVORO/ossl" OPENSSL_STATIC=1 \
  "$PY" -m pip wheel -q --no-deps --no-binary cryptography -w "$LAVORO/ruote" "cryptography==$CRYPTO"
unzip -q -o "$LAVORO"/ruote/cryptography-*.whl -d "$LAVORO/intel"

echo "== Unione delle due architetture"
for f in _cffi_backend.cpython-312-darwin.so cryptography/hazmat/bindings/_rust.abi3.so; do
  lipo -create "$VEND/$f" "$LAVORO/intel/$f" -output "$LAVORO/unito.so"
  mv "$LAVORO/unito.so" "$VEND/$f"
  codesign --force --sign - "$VEND/$f"
  lipo "$VEND/$f" -verify_arch x86_64 arm64
done
