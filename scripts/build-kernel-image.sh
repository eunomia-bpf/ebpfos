#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
JOBS=${2:-2}

if [ "${EBPFOS_ADMISSION_PROFILE+x}" != x ] || [ -z "$EBPFOS_ADMISSION_PROFILE" ]; then
	echo "EBPFOS_ADMISSION_PROFILE=production|fault-test is required" >&2
	echo "CONFIG_EBPFOS=y has no unsigned/non-admission kernel build mode" >&2
	exit 2
fi
ADMISSION_PROFILE=$EBPFOS_ADMISSION_PROFILE
TEST_KERNEL=${EBPFOS_TEST_KERNEL:-0}
case "$ADMISSION_PROFILE" in
	production|fault-test) ;;
	*)
		echo "unknown admission profile: $ADMISSION_PROFILE" >&2
		exit 2
		;;
esac
case "$TEST_KERNEL" in
	0|1) ;;
	*)
		echo "EBPFOS_TEST_KERNEL must be 0 or 1" >&2
		exit 2
		;;
esac
if [ "$TEST_KERNEL" -eq 1 ] && [ "$ADMISSION_PROFILE" != fault-test ]; then
	echo "EBPFOS_TEST_KERNEL=1 requires the fault-test admission profile" >&2
	exit 2
fi

OUT=${KERNEL_OUT:-"$ROOT/.build/kernel-x86_64-$ADMISSION_PROFILE"}
case "$OUT" in
	/*) ;;
	*) OUT="$ROOT/$OUT" ;;
esac

for tool in make gcc flex bison bc pahole openssl sha256sum find sort; do
	command -v "$tool" >/dev/null || { echo "missing $tool" >&2; exit 2; }
done
test -f "$KERNEL/kernel/ebpfos/Kconfig" || {
	echo "$KERNEL is not the pinned eBPFOS kernel submodule" >&2
	exit 2
}

ADMISSION_DIR="$ROOT/.build/admission/$ADMISSION_PROFILE"
ADMISSION_PUBLIC="$ADMISSION_DIR/public"
ADMISSION_PACKAGE="$ADMISSION_DIR/package"
ADMISSION_CERT="$ADMISSION_PUBLIC/root-cert.pem"
ADMISSION_CERT_DER="$ADMISSION_PUBLIC/root-cert.der"
ADMISSION_PROVENANCE="$ADMISSION_DIR/provenance.sha256"
if [ ! -d "$ADMISSION_DIR" ] || [ -L "$ADMISSION_DIR" ]; then
	echo "missing or unsafe admission profile: $ADMISSION_DIR" >&2
	exit 2
fi
if [ ! -d "$ADMISSION_PUBLIC" ] || [ -L "$ADMISSION_PUBLIC" ]; then
	echo "missing or unsafe admission public directory: $ADMISSION_PUBLIC" >&2
	exit 2
fi
if [ ! -d "$ADMISSION_PACKAGE" ] || [ -L "$ADMISSION_PACKAGE" ]; then
	echo "missing or unsafe admission package directory: $ADMISSION_PACKAGE" >&2
	exit 2
fi
if [ ! -f "$ADMISSION_CERT" ] || [ -L "$ADMISSION_CERT" ] || [ ! -s "$ADMISSION_CERT" ]; then
	echo "missing, linked, or empty admission root: $ADMISSION_CERT" >&2
	exit 2
fi
if [ ! -f "$ADMISSION_CERT_DER" ] || [ -L "$ADMISSION_CERT_DER" ] || [ ! -s "$ADMISSION_CERT_DER" ]; then
	echo "missing, linked, or empty admission DER root: $ADMISSION_CERT_DER" >&2
	exit 2
fi
PEM_COUNT=$(find "$ADMISSION_PUBLIC" -maxdepth 1 -type f -name '*.pem' | wc -l)
DER_COUNT=$(find "$ADMISSION_PUBLIC" -maxdepth 1 -type f -name '*.der' | wc -l)
if [ "$PEM_COUNT" -ne 1 ] || [ "$DER_COUNT" -ne 1 ]; then
	echo "admission profile must contain exactly one PEM/DER root pair" >&2
	exit 2
fi
CERT_BEGIN_COUNT=$(grep -c '^-----BEGIN CERTIFICATE-----$' "$ADMISSION_CERT" || true)
CERT_END_COUNT=$(grep -c '^-----END CERTIFICATE-----$' "$ADMISSION_CERT" || true)
if [ "$CERT_BEGIN_COUNT" -ne 1 ] || [ "$CERT_END_COUNT" -ne 1 ]; then
	echo "admission root must contain exactly one PEM certificate" >&2
	exit 2
fi
if grep -q 'PRIVATE KEY' "$ADMISSION_CERT"; then
	echo "admission root contains private key material" >&2
	exit 2
fi
openssl x509 -in "$ADMISSION_CERT" -noout -checkend 0 >/dev/null || {
	echo "invalid or expired admission root: $ADMISSION_CERT" >&2
	exit 2
}
openssl verify -CAfile "$ADMISSION_CERT" "$ADMISSION_CERT" >/dev/null || {
	echo "admission root is not self-verifying" >&2
	exit 2
}
openssl x509 -in "$ADMISSION_CERT" -outform DER | cmp -s - "$ADMISSION_CERT_DER" || {
	echo "PEM and DER admission roots differ" >&2
	exit 2
}
if [ ! -f "$ADMISSION_PROVENANCE" ] || [ -L "$ADMISSION_PROVENANCE" ] || [ ! -s "$ADMISSION_PROVENANCE" ]; then
	echo "missing admission provenance: $ADMISSION_PROVENANCE" >&2
	exit 2
fi
if grep -Ev '^[0-9a-f]{64}  (package|public)/[A-Za-z0-9._/-]+$' "$ADMISSION_PROVENANCE" | grep -q .; then
	echo "malformed admission provenance" >&2
	exit 2
fi
if grep -E '(^|/)\.\.?(/|$)|//' "$ADMISSION_PROVENANCE" >/dev/null; then
	echo "non-canonical path in admission provenance" >&2
	exit 2
fi
if ! sed 's/^[^ ]*  //' "$ADMISSION_PROVENANCE" | LC_ALL=C sort -c; then
	echo "admission provenance is not sorted" >&2
	exit 2
fi
PROVENANCE_COUNT=$(wc -l <"$ADMISSION_PROVENANCE")
PUBLIC_FILE_COUNT=$(find "$ADMISSION_PACKAGE" "$ADMISSION_PUBLIC" -type f | wc -l)
if [ "$PROVENANCE_COUNT" -ne "$PUBLIC_FILE_COUNT" ]; then
	echo "admission provenance does not cover the exact public file set" >&2
	exit 2
fi
if find "$ADMISSION_PACKAGE" "$ADMISSION_PUBLIC" -type l -print -quit | grep -q .; then
	echo "admission public file set contains a symlink" >&2
	exit 2
fi
(cd "$ADMISSION_DIR" && sha256sum -c provenance.sha256 >/dev/null) || {
	echo "admission provenance verification failed" >&2
	exit 2
}
(cd "$ADMISSION_PUBLIC" && sha256sum -c root-fingerprint.sha256 >/dev/null) || {
	echo "admission root fingerprint verification failed" >&2
	exit 2
}

if [ -L "$OUT" ] || { [ -e "$OUT" ] && [ ! -d "$OUT" ]; }; then
	echo "unsafe kernel output directory: $OUT" >&2
	exit 2
fi
STAMP="$OUT/.ebpfos-admission-profile"
if [ -d "$OUT" ] && [ ! -e "$STAMP" ] && [ ! -L "$STAMP" ] && \
	find "$OUT" -mindepth 1 -print -quit | grep -q .; then
	echo "refusing unowned/non-profile kernel output directory: $OUT" >&2
	exit 2
fi
mkdir -p "$OUT"
STAMP_EXPECTED="$OUT/.ebpfos-admission-profile.expected.$$"
CERTIFICATE_SHA256=$(sha256sum "$ADMISSION_CERT_DER" | awk '{print $1}')
PROVENANCE_SHA256=$(sha256sum "$ADMISSION_PROVENANCE" | awk '{print $1}')
printf 'profile=%s\ntest_kernel=%s\ncertificate=%s\ncertificate_sha256=%s\nprovenance_sha256=%s\n' \
	"$ADMISSION_PROFILE" "$TEST_KERNEL" "$ADMISSION_CERT" "$CERTIFICATE_SHA256" "$PROVENANCE_SHA256" \
	>"$STAMP_EXPECTED"
if [ -e "$STAMP" ] || [ -L "$STAMP" ]; then
	if [ ! -f "$STAMP" ] || [ -L "$STAMP" ] || ! cmp -s "$STAMP_EXPECTED" "$STAMP"; then
		rm -f -- "$STAMP_EXPECTED"
		echo "kernel output belongs to another admission profile/root: $OUT" >&2
		exit 2
	fi
	rm -f -- "$STAMP_EXPECTED"
else
	mv "$STAMP_EXPECTED" "$STAMP"
fi

make -C "$KERNEL" O="$OUT" x86_64_defconfig
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
	"$OUT/.config" "$ROOT/configs/ebpfos.config" "$ROOT/configs/ebpfos-admission.config"
"$KERNEL/scripts/config" --file "$OUT/.config" \
	--set-str EBPFOS_TRUSTED_KEYS "$ADMISSION_CERT"
if [ "$TEST_KERNEL" -eq 1 ]; then
	"$KERNEL/scripts/config" --file "$OUT/.config" \
		--enable KUNIT \
		--enable KUNIT_DEFAULT_ENABLED \
		--enable EBPFOS_KUNIT_TEST \
		--enable PROVE_LOCKING
fi
make -C "$KERNEL" O="$OUT" olddefconfig
for option in \
	CONFIG_EBPFOS=y \
	CONFIG_EBPFOS_KOPERATION=y \
	CONFIG_BPF_SYSCALL=y \
	CONFIG_TMPFS=y \
	CONFIG_DEVTMPFS=y \
	CONFIG_USERFAULTFD=y; do
	grep -qx "$option" "$OUT/.config" || {
		echo "required kernel option missing after merge: $option" >&2
		exit 2
	}
done
if [ "$TEST_KERNEL" -eq 1 ]; then
	for option in \
		CONFIG_KUNIT=y \
		CONFIG_EBPFOS_KUNIT_TEST=y \
		CONFIG_PROVE_LOCKING=y \
		CONFIG_LOCKDEP=y; do
		grep -qx "$option" "$OUT/.config" || {
			echo "required test-kernel option missing after merge: $option" >&2
			exit 2
		}
	done
fi
grep -Fqx "CONFIG_EBPFOS_TRUSTED_KEYS=\"$ADMISSION_CERT\"" "$OUT/.config" || {
	echo "kernel config does not contain the exact admission root" >&2
	exit 2
}
make -C "$KERNEL" O="$OUT" -j"$JOBS" bzImage vmlinux
printf 'profile=%s\nimage=%s\nvmlinux=%s\n' \
	"$ADMISSION_PROFILE" "$OUT/arch/x86/boot/bzImage" "$OUT/vmlinux"
