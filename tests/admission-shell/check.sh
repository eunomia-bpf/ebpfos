#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
mkdir -p "$ROOT/.build"
TMP=$(mktemp -d "$ROOT/.build/admission-shell.XXXXXX")
cleanup()
{
	case "$TMP" in
		"$ROOT/.build/admission-shell."*) rm -rf -- "$TMP" ;;
		*) echo "refusing unsafe test cleanup: $TMP" >&2 ;;
	esac
}
trap cleanup EXIT HUP INT TERM

fail()
{
	echo "admission-shell: $*" >&2
	exit 1
}

expect_fail()
{
	LABEL=$1
	shift
	if "$@" >"$TMP/$LABEL.stdout" 2>"$TMP/$LABEL.stderr"; then
		fail "expected failure: $LABEL"
	fi
}

sh -n "$ROOT/scripts/prepare-admission-profile.sh"
sh -n "$ROOT/scripts/build-kernel-image.sh"
sh -n "$ROOT/scripts/build-initramfs.sh"
sh -n "$ROOT/scripts/run-qemu.sh"
python3 - "$ROOT/scripts/admission-request-plan.py" <<'PY'
import ast
import pathlib
import sys

ast.parse(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
PY

grep -Fq 'openssl cms -sign -binary -noattr -nosmimecap -md sha256' \
	"$ROOT/scripts/prepare-admission-profile.sh" || fail "missing exact detached CMS command"
grep -Fq 'sha256:ff90f2d1a696813feba062600d9c833ecb7d6508bab7718aef0a0ec255bb45fb' \
	"$ROOT/scripts/prepare-admission-profile.sh" || fail "missing compiler-policy pin"
grep -Fq 'sha256:05528b7df3706a6ecc4c2168c01cbad8d5353e9c46ab3e482763df0b225f278a' \
	"$ROOT/scripts/prepare-admission-profile.sh" || fail "missing production runtime pin"
grep -Fq 'sha256:40f6ac8b59bd88041a6cb945cfd2fccf47c33c14462bc14793be00e9e3f7a494' \
	"$ROOT/scripts/prepare-admission-profile.sh" || fail "missing fault-test runtime pin"
grep -Fq 'PRIVATE KEY' "$ROOT/scripts/build-initramfs.sh" ||
	fail "initramfs builder does not reject private key content"
grep -Fq 'EBPFOS_SIGNED_ADMISSION_PASS' "$ROOT/scripts/run-qemu.sh" ||
	fail "QEMU checker does not require signed admission evidence"
grep -qx 'CONFIG_USERFAULTFD=y' "$ROOT/configs/ebpfos-admission.config" || \
	fail "admission config does not force USERFAULTFD"
if grep -q '^CONFIG_EBPFOS_TRUSTED_KEYS=' "$ROOT/configs/ebpfos-admission.config"; then
	fail "trusted root must be injected per profile, not pinned in a shared config"
fi

expect_fail empty-profile env EBPFOS_ADMISSION_PROFILE= \
	sh "$ROOT/scripts/build-kernel-image.sh"
expect_fail invalid-profile env EBPFOS_ADMISSION_PROFILE=unknown \
	sh "$ROOT/scripts/build-kernel-image.sh"
expect_fail invalid-prepare-profile sh "$ROOT/scripts/prepare-admission-profile.sh" unknown
expect_fail invalid-cert-days env EBPFOS_ADMISSION_CERT_DAYS=0 \
	sh "$ROOT/scripts/prepare-admission-profile.sh" production

PACKAGE="$TMP/package"
python3 - "$PACKAGE" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

package = Path(sys.argv[1])
files = {
    "policies/g1.signing-payload.bin": b"policy-g1\x00",
    "descriptors/production-v1.signing-payload.bin": b"production-v1\x00",
    "descriptors/production-v2.signing-payload.bin": b"production-v2\x00",
    "maps/synthetic.array.img": bytes(range(32)),
}
for name, data in files.items():
    path = package / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

def record(name: str) -> dict[str, object]:
    data = (package / name).read_bytes()
    return {
        "file": name,
        "sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
        "size": len(data),
    }

requests = []
for request_id, kind, payload in (
    ("policy-g1", "policy-record", "policies/g1.signing-payload.bin"),
    ("production-v1", "component-descriptor", "descriptors/production-v1.signing-payload.bin"),
    ("production-v2", "component-descriptor", "descriptors/production-v2.signing-payload.bin"),
):
    requests.append(
        {
            "detached_signature_file": f"signatures/{request_id}.p7s",
            "id": request_id,
            "kind": kind,
            "max_signature_bytes": 16384,
            "payload": record(payload),
            "root_bundle_id": "file-provider-production-root-v1",
            "signature_format": "pkcs7-detached-der",
            "signer_class": "production",
        }
    )
request = {
    "artifact_kind": "external-signing-request",
    "format_version": 1,
    "private_key_operations_permitted": False,
    "profile": "production",
    "realm_id": "11df03bf203375e4d74418d780c9764b",
    "requests": requests,
}
request_bytes = json.dumps(request, sort_keys=True, separators=(",", ":")).encode() + b"\n"
(package / "signing-request.json").write_bytes(request_bytes)
request_record = {
    "file": "signing-request.json",
    "sha256": "sha256:" + hashlib.sha256(request_bytes).hexdigest(),
    "size": len(request_bytes),
}
manifest = {
    "artifact_kind": "kernel-admission-package-foundation",
    "format_version": 1,
    "host_compiler_admission_complete": True,
    "package_admissible": False,
    "profile": "production",
    "realm_id": "11df03bf203375e4d74418d780c9764b",
    "root_bundle_id": "file-provider-production-root-v1",
    "runtime_enrollment_complete": False,
    "signatures": {
        "request_manifest": request_record,
        "requests": requests,
        "status": "required-external",
    },
    "signer_class": "production",
    "signing_complete": False,
    "test_only": False,
    "trust_anchors": {
        "compiler_policy": {
            "sha256": "sha256:ff90f2d1a696813feba062600d9c833ecb7d6508bab7718aef0a0ec255bb45fb"
        },
        "kernel_abi_sha256": "sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
        "runtime_policy": {
            "sha256": "sha256:05528b7df3706a6ecc4c2168c01cbad8d5353e9c46ab3e482763df0b225f278a"
        },
    },
    "trusted_files": [record(name) for name in sorted(files)],
}
manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode() + b"\n"
(package / "package.manifest.json").write_bytes(manifest_bytes)
load_check = {
    "artifact_kind": "kernel-admission-load-check",
    "format_version": 1,
    "package_admissible": False,
    "package_manifest": {
        "file": "package.manifest.json",
        "sha256": "sha256:" + hashlib.sha256(manifest_bytes).hexdigest(),
        "size": len(manifest_bytes),
    },
    "production_test_separation": {
        "cross_realm_artifacts_permitted": False,
        "profile": "production",
        "root_bundle_id": "file-provider-production-root-v1",
        "signer_class": "production",
    },
    "profile": "production",
    "realm_id": "11df03bf203375e4d74418d780c9764b",
    "runtime_enrollment_complete": False,
    "signing_complete": False,
    "test_only": False,
}
(package / "package.load-check.json").write_text(
    json.dumps(load_check, sort_keys=True, separators=(",", ":")) + "\n",
    encoding="utf-8",
)
PY

python3 "$ROOT/scripts/admission-request-plan.py" production "$PACKAGE" >"$TMP/plan.tsv"
[ "$(wc -l <"$TMP/plan.tsv")" -eq 3 ] || fail "valid package did not yield three requests"

mutate_request()
{
	MODE=$1
	DEST="$TMP/$MODE"
	cp -R "$PACKAGE" "$DEST"
	python3 - "$DEST" "$MODE" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

package = Path(sys.argv[1])
mode = sys.argv[2]
request_path = package / "signing-request.json"
manifest_path = package / "package.manifest.json"
load_check_path = package / "package.load-check.json"
request = json.loads(request_path.read_text(encoding="utf-8"))
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
load_check = json.loads(load_check_path.read_text(encoding="utf-8"))
if mode == "wrong-root":
    request["requests"][0]["root_bundle_id"] = "untrusted-root"
elif mode == "wrong-realm":
    request["realm_id"] = "00" * 16
    manifest["realm_id"] = "00" * 16
elif mode == "wrong-signature-path":
    request["requests"][0]["detached_signature_file"] = "../escaped.p7s"
elif mode == "duplicate-request":
    request["requests"][1]["id"] = request["requests"][0]["id"]
elif mode == "wrong-digest":
    request["requests"][0]["payload"]["sha256"] = "sha256:" + "00" * 32
else:
    raise SystemExit(f"unknown mutation {mode}")
manifest["signatures"]["requests"] = request["requests"]
request_bytes = json.dumps(request, sort_keys=True, separators=(",", ":")).encode() + b"\n"
request_path.write_bytes(request_bytes)
manifest["signatures"]["request_manifest"] = {
    "file": "signing-request.json",
    "sha256": "sha256:" + hashlib.sha256(request_bytes).hexdigest(),
    "size": len(request_bytes),
}
manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode() + b"\n"
manifest_path.write_bytes(manifest_bytes)
load_check["package_manifest"] = {
    "file": "package.manifest.json",
    "sha256": "sha256:" + hashlib.sha256(manifest_bytes).hexdigest(),
    "size": len(manifest_bytes),
}
load_check_path.write_text(
    json.dumps(load_check, sort_keys=True, separators=(",", ":")) + "\n",
    encoding="utf-8",
)
PY
	expect_fail "$MODE" python3 "$ROOT/scripts/admission-request-plan.py" production "$DEST"
}

mutate_request wrong-root
mutate_request wrong-realm
mutate_request wrong-signature-path
mutate_request duplicate-request
mutate_request wrong-digest

cp -R "$PACKAGE" "$TMP/bad-map"
printf 'corruption' >>"$TMP/bad-map/maps/synthetic.array.img"
expect_fail bad-map python3 "$ROOT/scripts/admission-request-plan.py" production "$TMP/bad-map"

cp -R "$PACKAGE" "$TMP/preexisting-signature"
mkdir -p "$TMP/preexisting-signature/signatures"
printf 'not DER' >"$TMP/preexisting-signature/signatures/policy-g1.p7s"
expect_fail preexisting-signature python3 "$ROOT/scripts/admission-request-plan.py" \
	production "$TMP/preexisting-signature"

umask 077
mkdir -p "$TMP/cms/production" "$TMP/cms/fault-test"
printf 'frozen signing payload\n' >"$TMP/cms/payload.bin"
for PROFILE in production fault-test; do
	openssl req -new -newkey rsa:2048 -nodes -x509 -sha256 -days 1 \
		-subj "/CN=admission-shell-$PROFILE/" \
		-addext "basicConstraints=critical,CA:TRUE" \
		-addext "keyUsage=critical,digitalSignature,keyCertSign" \
		-keyout "$TMP/cms/$PROFILE/root-key.pem" \
		-out "$TMP/cms/$PROFILE/root-cert.pem" >/dev/null 2>&1
done
cmp -s "$TMP/cms/production/root-cert.pem" "$TMP/cms/fault-test/root-cert.pem" && \
	fail "production and fault-test roots are not distinct"

openssl cms -sign -binary -noattr -nosmimecap -md sha256 \
	-in "$TMP/cms/payload.bin" \
	-signer "$TMP/cms/production/root-cert.pem" \
	-inkey "$TMP/cms/production/root-key.pem" \
	-outform DER -out "$TMP/cms/payload.p7s"
[ "$(wc -c <"$TMP/cms/payload.p7s")" -le 16384 ] || fail "CMS signature exceeds wire bound"
openssl cms -verify -binary -inform DER -in "$TMP/cms/payload.p7s" \
	-content "$TMP/cms/payload.bin" -CAfile "$TMP/cms/production/root-cert.pem" \
	-purpose any -out /dev/null >/dev/null 2>&1 || fail "valid detached CMS rejected"
if openssl cms -verify -binary -inform DER -in "$TMP/cms/payload.p7s" \
	-CAfile "$TMP/cms/production/root-cert.pem" -purpose any \
	-out /dev/null >/dev/null 2>&1; then
	fail "CMS unexpectedly contains attached content"
fi
expect_fail wrong-cms-root openssl cms -verify -binary -inform DER \
	-in "$TMP/cms/payload.p7s" -content "$TMP/cms/payload.bin" \
	-CAfile "$TMP/cms/fault-test/root-cert.pem" -purpose any -out /dev/null
cp "$TMP/cms/payload.bin" "$TMP/cms/mutated-payload.bin"
printf 'x' >>"$TMP/cms/mutated-payload.bin"
expect_fail wrong-cms-digest openssl cms -verify -binary -inform DER \
	-in "$TMP/cms/payload.p7s" -content "$TMP/cms/mutated-payload.bin" \
	-CAfile "$TMP/cms/production/root-cert.pem" -purpose any -out /dev/null

KERNEL_ROOT="$TMP/kernel-repo"
FAKE_BIN="$TMP/fake-bin"
mkdir -p \
	"$KERNEL_ROOT/scripts" \
	"$KERNEL_ROOT/configs" \
	"$KERNEL_ROOT/kernel/kernel/ebpfos" \
	"$KERNEL_ROOT/kernel/scripts/kconfig" \
	"$FAKE_BIN"
cp "$ROOT/scripts/build-kernel-image.sh" "$KERNEL_ROOT/scripts/"
cp "$ROOT/configs/ebpfos.config" "$ROOT/configs/ebpfos-admission.config" \
	"$KERNEL_ROOT/configs/"
cp "$ROOT/kernel/scripts/kconfig/merge_config.sh" "$KERNEL_ROOT/kernel/scripts/kconfig/"
cp "$ROOT/kernel/scripts/config" "$KERNEL_ROOT/kernel/scripts/"
printf 'config EBPFOS\n\tbool\n' >"$KERNEL_ROOT/kernel/kernel/ebpfos/Kconfig"
python3 - "$FAKE_BIN/make" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
path.write_text(
    """#!/bin/sh
set -eu
output=
targets=
for argument do
    case "$argument" in
        O=*) output=${argument#O=} ;;
        *) targets="$targets $argument" ;;
    esac
done
test -n "$output"
mkdir -p "$output"
case "$targets" in
    *x86_64_defconfig*) : >"$output/.config" ;;
esac
case "$targets" in
    *bzImage*)
        mkdir -p "$output/arch/x86/boot"
        : >"$output/arch/x86/boot/bzImage"
        : >"$output/vmlinux"
        ;;
esac
""",
    encoding="utf-8",
)
path.chmod(0o755)
PY

PROFILE_DIR="$KERNEL_ROOT/.build/admission/production"
mkdir -p "$PROFILE_DIR/public" "$PROFILE_DIR/package"
cp "$TMP/cms/production/root-cert.pem" "$PROFILE_DIR/public/root-cert.pem"
openssl x509 -in "$PROFILE_DIR/public/root-cert.pem" -outform DER \
	-out "$PROFILE_DIR/public/root-cert.der"
(cd "$PROFILE_DIR/public" && sha256sum root-cert.der >root-fingerprint.sha256)
printf 'signed-package-fixture\n' >"$PROFILE_DIR/package/fixture.bin"
(
	cd "$PROFILE_DIR"
	find package public -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
) >"$PROFILE_DIR/provenance.sha256"

ADMISSION_OUT="$KERNEL_ROOT/.build/kernel-production"
PATH="$FAKE_BIN:$PATH" EBPFOS_ADMISSION_PROFILE=production KERNEL_OUT="$ADMISSION_OUT" \
	sh "$KERNEL_ROOT/scripts/build-kernel-image.sh" "$KERNEL_ROOT/kernel" 1 \
	>"$TMP/kernel-admission.stdout"
grep -qx 'CONFIG_USERFAULTFD=y' "$ADMISSION_OUT/.config" || \
	fail "profile build did not inject USERFAULTFD"
grep -Fqx "CONFIG_EBPFOS_TRUSTED_KEYS=\"$PROFILE_DIR/public/root-cert.pem\"" \
	"$ADMISSION_OUT/.config" || fail "profile build did not inject the exact root"
grep -qx 'profile=production' "$ADMISSION_OUT/.ebpfos-admission-profile" || \
	fail "profile build did not stamp its isolated output"

expect_fail missing-root env PATH="$FAKE_BIN:$PATH" EBPFOS_ADMISSION_PROFILE=fault-test \
	KERNEL_OUT="$KERNEL_ROOT/.build/kernel-missing" \
	sh "$KERNEL_ROOT/scripts/build-kernel-image.sh" "$KERNEL_ROOT/kernel" 1
cp "$PROFILE_DIR/public/root-cert.pem" "$TMP/root-cert.saved.pem"
: >"$PROFILE_DIR/public/root-cert.pem"
expect_fail empty-root env PATH="$FAKE_BIN:$PATH" EBPFOS_ADMISSION_PROFILE=production \
	KERNEL_OUT="$KERNEL_ROOT/.build/kernel-empty" \
	sh "$KERNEL_ROOT/scripts/build-kernel-image.sh" "$KERNEL_ROOT/kernel" 1
cp "$TMP/root-cert.saved.pem" "$PROFILE_DIR/public/root-cert.pem"
cp "$PROFILE_DIR/public/root-cert.pem" "$PROFILE_DIR/public/second-root.pem"
expect_fail multiple-roots env PATH="$FAKE_BIN:$PATH" EBPFOS_ADMISSION_PROFILE=production \
	KERNEL_OUT="$KERNEL_ROOT/.build/kernel-multiple" \
	sh "$KERNEL_ROOT/scripts/build-kernel-image.sh" "$KERNEL_ROOT/kernel" 1
rm "$PROFILE_DIR/public/second-root.pem"

expect_fail missing-required-profile env PATH="$FAKE_BIN:$PATH" \
	KERNEL_OUT="$KERNEL_ROOT/.build/kernel-plain" \
	sh "$KERNEL_ROOT/scripts/build-kernel-image.sh" "$KERNEL_ROOT/kernel" 1

printf 'admission-shell: PASS\n'
