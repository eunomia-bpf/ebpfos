#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
PROFILE_DIR=${1:-}
BUNDLE=${2:-}

if [ "$#" -ne 2 ] || [ ! -d "$PROFILE_DIR/private" ] || [ ! -d "$BUNDLE" ]; then
	echo "usage: $0 ADMISSION_PROFILE_DIR EXECUTOR_ROOT_BUNDLE" >&2
	exit 2
fi
case "$PROFILE_DIR" in "$ROOT/.build/admission/fault-test") ;; *)
	echo "executor-root signing is confined to the ignored fault-test profile" >&2
	exit 2
esac
case "$BUNDLE" in "$ROOT/.build/"*) ;; *)
	echo "executor-root bundle must remain under the ignored build tree" >&2
	exit 2
esac
KEY="$PROFILE_DIR/private/root-key.pem"
CERT="$PROFILE_DIR/public/root-cert.pem"
if [ ! -f "$KEY" ] || [ ! -f "$CERT" ]; then
	echo "missing ephemeral fault-test signer" >&2
	exit 2
fi

PLAN=$(mktemp "$PROFILE_DIR/private/executor-root-plan.XXXXXX")
SIGNATURE_TMP=
cleanup()
{
	if [ -n "${SIGNATURE_TMP:-}" ] && [ -f "$SIGNATURE_TMP" ]; then
		rm -f -- "$SIGNATURE_TMP"
	fi
	if [ -n "${PLAN:-}" ] && [ -f "$PLAN" ]; then
		rm -f -- "$PLAN"
	fi
}
trap cleanup EXIT HUP INT TERM
python3 - "$BUNDLE/manifest.json" >"$PLAN" <<'PY'
import json, pathlib, re, sys
manifest = json.loads(pathlib.Path(sys.argv[1]).read_bytes())
requests = manifest.get("signing_requests")
if not isinstance(requests, list) or not requests:
    raise SystemExit("invalid executor-root signing request set")
seen = set()
safe = re.compile(r"[A-Za-z0-9._/-]+\Z")
for item in requests:
    if set(item) != {"id", "payload", "signature", "max_signature_bytes"}:
        raise SystemExit("invalid executor-root signing request fields")
    values = (item["id"], item["payload"], item["signature"])
    if (not all(isinstance(value, str) and safe.fullmatch(value) for value in values)
            or item["id"] in seen or ".." in pathlib.PurePosixPath(item["payload"]).parts
            or ".." in pathlib.PurePosixPath(item["signature"]).parts
            or item["max_signature_bytes"] != 16384):
        raise SystemExit("unsafe executor-root signing request")
    seen.add(item["id"])
    print(*values, item["max_signature_bytes"], sep="\t")
PY

TAB=$(printf '\t')
SIGNED_COUNT=$(wc -l <"$PLAN")
while IFS="$TAB" read -r REQUEST_ID PAYLOAD_REL SIGNATURE_REL MAXIMUM; do
	PAYLOAD="$BUNDLE/$PAYLOAD_REL"
	SIGNATURE="$BUNDLE/$SIGNATURE_REL"
	TMP="$SIGNATURE.tmp"
	SIGNATURE_TMP=$TMP
	if [ ! -f "$PAYLOAD" ] || [ -e "$SIGNATURE" ] || [ -e "$TMP" ]; then
		echo "unsafe or already signed executor-root request: $REQUEST_ID" >&2
		exit 2
	fi
	openssl cms -sign -binary -noattr -nosmimecap -md sha256 \
		-in "$PAYLOAD" -signer "$CERT" -inkey "$KEY" \
		-outform DER -out "$TMP"
	SIZE=$(wc -c <"$TMP")
	if [ "$SIZE" -le 0 ] || [ "$SIZE" -gt "$MAXIMUM" ]; then
		echo "executor-root signature size outside bound: $REQUEST_ID" >&2
		exit 2
	fi
	openssl cms -verify -binary -inform DER -in "$TMP" -content "$PAYLOAD" \
		-CAfile "$CERT" -purpose any -out /dev/null >/dev/null 2>&1 || {
		echo "executor-root signature verification failed: $REQUEST_ID" >&2
		exit 2
	}
	mv "$TMP" "$SIGNATURE"
	SIGNATURE_TMP=
	chmod 0644 "$SIGNATURE"
done <"$PLAN"

if grep -R -a -l -- 'PRIVATE KEY' "$BUNDLE" 2>/dev/null | grep -q .; then
	echo "private key material escaped into executor-root bundle" >&2
	exit 2
fi
rm -f -- "$PLAN"
PLAN=
printf 'EXECUTOR_ROOT_SIGNED descriptors=%s private_material=0\n' \
	"$SIGNED_COUNT"
