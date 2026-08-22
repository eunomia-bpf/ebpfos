#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
PROFILE=${1:-}
BASE="$ROOT/.build/admission"
COMPILER_POLICY_SHA256=sha256:0f964748093403ba524d85df100032ec503036804930994a161b7acfd150ec26
CERT_DAYS=${EBPFOS_ADMISSION_CERT_DAYS:-7}

if [ "$#" -ne 1 ]; then
	echo "usage: $0 production|fault-test" >&2
	exit 2
fi
case "$PROFILE" in
	production)
		RUNTIME_POLICY="$ROOT/contracts/policy/file-provider-runtime-production.json"
		RUNTIME_POLICY_SHA256=sha256:b4721fb33796ca60ff946729ab8f1fa224c5b1137071402f21343df3be8fa8a4
		OTHER_PROFILE=fault-test
		;;
	fault-test)
		RUNTIME_POLICY="$ROOT/contracts/policy/file-provider-runtime-fault-test.json"
		RUNTIME_POLICY_SHA256=sha256:a597817ac01850e04bebdf0002ff2d7a4a566c84b6a4e5a6cc6e8f60403076ac
		OTHER_PROFILE=production
		;;
	*)
		echo "unknown admission profile: $PROFILE" >&2
		exit 2
		;;
esac
case "$CERT_DAYS" in
	''|*[!0-9]*)
		echo "EBPFOS_ADMISSION_CERT_DAYS must be an integer from 1 through 30" >&2
		exit 2
		;;
esac
if ! [ "$CERT_DAYS" -ge 1 ] 2>/dev/null || ! [ "$CERT_DAYS" -le 30 ] 2>/dev/null; then
	echo "EBPFOS_ADMISSION_CERT_DAYS must be an integer from 1 through 30" >&2
	exit 2
fi

for tool in python3 openssl sha256sum find sort xargs mktemp git; do
	command -v "$tool" >/dev/null || {
		echo "missing $tool" >&2
		exit 2
	}
done
for input in \
	"$ROOT/contracts/file-provider.json" \
	"$ROOT/contracts/policy/file-provider-admission.json" \
	"$RUNTIME_POLICY" \
	"$ROOT/tools/component-gen/component_gen.py" \
	"$ROOT/scripts/admission-request-plan.py"; do
	test -f "$input" || {
		echo "missing admission input: $input" >&2
		exit 2
	}
done

test ! -L "$ROOT/.build" || {
	echo "$ROOT/.build must not be a symlink" >&2
	exit 2
}
mkdir -p "$ROOT/.build"
test ! -L "$BASE" || {
	echo "$BASE must not be a symlink" >&2
	exit 2
}
mkdir -p "$BASE"
git -C "$ROOT" check-ignore -q .build/admission/.ignore-probe || {
	echo ".build/admission is not ignored by git" >&2
	exit 2
}

TARGET="$BASE/$PROFILE"
if [ -e "$TARGET" ] || [ -L "$TARGET" ]; then
	echo "refusing to replace existing admission profile: $TARGET" >&2
	exit 2
fi

umask 077
STAGE=$(mktemp -d "$BASE/.$PROFILE.XXXXXX")
cleanup()
{
	if [ -n "${STAGE:-}" ]; then
		case "$STAGE" in
			"$BASE/.$PROFILE."*) rm -rf -- "$STAGE" ;;
			*) echo "refusing unsafe admission cleanup: $STAGE" >&2 ;;
		esac
	fi
}
trap cleanup EXIT HUP INT TERM

mkdir -p "$STAGE/private" "$STAGE/public"
chmod 0700 "$STAGE/private"
KEY="$STAGE/private/root-key.pem"
CERT="$STAGE/public/root-cert.pem"
CERT_DER="$STAGE/public/root-cert.der"

openssl req -new -newkey rsa:3072 -nodes -x509 -sha256 -days "$CERT_DAYS" \
	-subj "/CN=eBPFOS $PROFILE ephemeral admission root/" \
	-addext "basicConstraints=critical,CA:TRUE" \
	-addext "keyUsage=critical,digitalSignature,keyCertSign" \
	-keyout "$KEY" -out "$CERT" >/dev/null 2>&1
chmod 0600 "$KEY"
openssl pkey -in "$KEY" -check -noout >/dev/null
openssl x509 -in "$CERT" -noout -checkend 0 >/dev/null
openssl x509 -in "$CERT" -outform DER -out "$CERT_DER"

CERT_BEGIN_COUNT=$(grep -c '^-----BEGIN CERTIFICATE-----$' "$CERT" || true)
CERT_END_COUNT=$(grep -c '^-----END CERTIFICATE-----$' "$CERT" || true)
if [ "$CERT_BEGIN_COUNT" -ne 1 ] || [ "$CERT_END_COUNT" -ne 1 ]; then
	echo "generated root is not exactly one PEM certificate" >&2
	exit 2
fi
if grep -q 'PRIVATE KEY' "$CERT"; then
	echo "generated public certificate contains private key material" >&2
	exit 2
fi

python3 "$ROOT/tools/component-gen/component_gen.py" package \
	"$ROOT/contracts/file-provider.json" \
	--policy "$ROOT/contracts/policy/file-provider-admission.json" \
	--expected-policy-hash "$COMPILER_POLICY_SHA256" \
	--runtime-policy "$RUNTIME_POLICY" \
	--expected-runtime-policy-hash "$RUNTIME_POLICY_SHA256" \
	--source-root "$ROOT" \
	--output-dir "$STAGE/package" >"$STAGE/private/component-gen.files"

PLAN="$STAGE/private/signing-plan.tsv"
python3 "$ROOT/scripts/admission-request-plan.py" "$PROFILE" "$STAGE/package" >"$PLAN"
test -s "$PLAN" || {
	echo "empty admission signing plan" >&2
	exit 2
}

TAB=$(printf '\t')
while IFS="$TAB" read -r REQUEST_ID PAYLOAD_REL SIGNATURE_REL MAXIMUM; do
	if [ -z "$REQUEST_ID" ] || [ -z "$PAYLOAD_REL" ] || [ -z "$SIGNATURE_REL" ]; then
		echo "malformed admission signing plan" >&2
		exit 2
	fi
	PAYLOAD="$STAGE/package/$PAYLOAD_REL"
	SIGNATURE="$STAGE/package/$SIGNATURE_REL"
	SIGNATURE_TMP="$SIGNATURE.tmp"
	mkdir -p "$(dirname -- "$SIGNATURE")"
	openssl cms -sign -binary -noattr -nosmimecap -md sha256 \
		-in "$PAYLOAD" -signer "$CERT" -inkey "$KEY" \
		-outform DER -out "$SIGNATURE_TMP"
	openssl asn1parse -inform DER -in "$SIGNATURE_TMP" >/dev/null
	SIGNATURE_SIZE=$(wc -c <"$SIGNATURE_TMP")
	if [ "$SIGNATURE_SIZE" -le 0 ] || [ "$SIGNATURE_SIZE" -gt "$MAXIMUM" ]; then
		echo "signature size outside frozen bound for $REQUEST_ID: $SIGNATURE_SIZE" >&2
		exit 2
	fi
	openssl cms -verify -binary -inform DER -in "$SIGNATURE_TMP" \
		-content "$PAYLOAD" -CAfile "$CERT" -purpose any -out /dev/null >/dev/null 2>&1 || {
		echo "offline CMS verification failed for $REQUEST_ID" >&2
		exit 2
	}
	if openssl cms -verify -binary -inform DER -in "$SIGNATURE_TMP" \
		-CAfile "$CERT" -purpose any -out /dev/null >/dev/null 2>&1; then
		echo "CMS signature unexpectedly contains attached content for $REQUEST_ID" >&2
		exit 2
	fi
	mv "$SIGNATURE_TMP" "$SIGNATURE"
	chmod 0644 "$SIGNATURE"
done <"$PLAN"

while IFS="$TAB" read -r REQUEST_ID PAYLOAD_REL SIGNATURE_REL MAXIMUM; do
	PAYLOAD="$STAGE/package/$PAYLOAD_REL"
	SIGNATURE="$STAGE/package/$SIGNATURE_REL"
	SIGNATURE_SIZE=$(wc -c <"$SIGNATURE")
	if [ "$SIGNATURE_SIZE" -le 0 ] || [ "$SIGNATURE_SIZE" -gt "$MAXIMUM" ]; then
		echo "published signature size outside frozen bound for $REQUEST_ID" >&2
		exit 2
	fi
	openssl cms -verify -binary -inform DER -in "$SIGNATURE" \
		-content "$PAYLOAD" -CAfile "$CERT" -purpose any -out /dev/null >/dev/null 2>&1 || {
		echo "published CMS verification failed for $REQUEST_ID" >&2
		exit 2
	}
done <"$PLAN"

REQUEST_COUNT=$(wc -l <"$PLAN")
SIGNATURE_COUNT=$(find "$STAGE/package/signatures" -type f -name '*.p7s' | wc -l)
if [ "$SIGNATURE_COUNT" -ne "$REQUEST_COUNT" ]; then
	echo "signature inventory mismatch: requests=$REQUEST_COUNT signatures=$SIGNATURE_COUNT" >&2
	exit 2
fi
if find "$STAGE/public" "$STAGE/package" -type l -print -quit | grep -q .; then
	echo "public admission output contains a symlink" >&2
	exit 2
fi
if grep -R -I -q 'PRIVATE KEY-----' "$STAGE/public" "$STAGE/package"; then
	echo "private key material escaped the private admission directory" >&2
	exit 2
fi

(cd "$STAGE/public" && sha256sum root-cert.der >root-fingerprint.sha256)
PROVENANCE="$STAGE/provenance.sha256"
(
	cd "$STAGE"
	find package public -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
) >"$PROVENANCE"
sed 's/^[^ ]*  //' "$PROVENANCE" | LC_ALL=C sort -c
(cd "$STAGE" && sha256sum -c provenance.sha256 >/dev/null)
if grep -q 'private/' "$PROVENANCE"; then
	echo "private admission input leaked into public provenance" >&2
	exit 2
fi

find "$STAGE/public" "$STAGE/package" -type d -exec chmod 0755 {} +
find "$STAGE/public" "$STAGE/package" -type f -exec chmod 0644 {} +
chmod 0644 "$PROVENANCE"
find "$STAGE/private" -type d -exec chmod 0700 {} +
find "$STAGE/private" -type f -exec chmod 0600 {} +

OTHER_CERT="$BASE/$OTHER_PROFILE/public/root-cert.der"
if [ -f "$OTHER_CERT" ] && cmp -s "$CERT_DER" "$OTHER_CERT"; then
	echo "production and fault-test roots must be distinct" >&2
	exit 2
fi

mv "$STAGE" "$TARGET"
STAGE=
printf 'profile=%s\npackage=%s\ncertificate=%s\nprovenance=%s\n' \
	"$PROFILE" "$TARGET/package" "$TARGET/public/root-cert.pem" "$TARGET/provenance.sha256"
