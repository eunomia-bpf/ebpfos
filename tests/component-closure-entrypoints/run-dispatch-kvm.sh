#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Real-KVM proof that the production typed dispatcher routes one component
# package's methods through its published roles.
#
# Two entrypoints of ONE object are sealed and published as two component roles
# of one object.  The caller loads the import manifest that the package
# manifest emitted, and every call goes through
# bpf_ebpfos_executor_root_call with a typed 304-byte frame:
#
#   role A / method 16 must reach entry.one  -> 5*3+1 = 16
#   role B / method 47 must reach entry.two  -> 5*5+2 = 27
#   a method the role does not publish must not route at all (ENOENT), and no
#   provider may be entered;
#   a replacement moves both calls to the new epoch with the same handles.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
cert=${2:?admission certificate required}
key=${3:?admission key required}
tests="$root/tests/component-closure-entrypoints"
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-dispatch-kvm.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM

trust_fail() {
	printf 'COMPONENT_PACKAGE_DISPATCH_TRUST_FAIL %s\n' "$1" >&2
	exit 1
}

embedded_cert="$kernel_out/kernel/ebpfos/ebpfos_x509_certificate_list"
[ -s "$embedded_cert" ] || trust_fail "embedded_certificate_missing"
openssl x509 -in "$cert" -outform DER -out "$work/supplied-cert.der" \
	2>/dev/null || trust_fail "supplied_certificate_invalid"
cmp -s "$embedded_cert" "$work/supplied-cert.der" ||
	trust_fail "certificate_mismatch"
openssl x509 -in "$cert" -pubkey -noout 2>/dev/null |
	openssl pkey -pubin -outform DER -out "$work/cert-public.der" \
	2>/dev/null || trust_fail "certificate_public_key_invalid"
openssl pkey -in "$key" -pubout -outform DER -out "$work/key-public.der" \
	2>/dev/null || trust_fail "private_key_invalid"
cmp -s "$work/cert-public.der" "$work/key-public.der" ||
	trust_fail "private_key_mismatch"
printf 'COMPONENT_PACKAGE_DISPATCH_TRUST_PASS identity=embedded-root\n'

for name in dispatch caller-dispatch; do
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -I"$root/components/include" \
		-Wall -Wextra -Werror -c "$tests/$name.bpf.c" \
		-o "$work/$name.bpf.o"
done
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
btf=$($bpftool btf dump file "$kernel_out/vmlinux" format raw)
call_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_call\047"{gsub(/[][]/,"",$1);print $1}')
publish_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_publish\047"{gsub(/[][]/,"",$1);print $1}')
test -n "$call_id" && test -n "$publish_id"

contract=$(python3 -c 'import hashlib;print(hashlib.sha256(b"dispatch-contract").hexdigest())')
prototype=$(python3 -c 'import hashlib;print(hashlib.sha256(b"dispatch-prototype").hexdigest())')
object_id=$((0x43414c4c54455354))
provider_type=$((0x43414c4c50524f56))
schema=$((0x43414c4c5343484d))
call_abi=$((0x454243414c4c0001))

cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$tests/emit-dispatch-package.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" \
	"$root/cmd/ebpfos-elf.c" -o "$work/emit"

# The manifest is measured from the object with the loader's own builder, then
# bound back to it, so the routing table and the published roles cannot drift.
printf 'syscall/dispatch_entry_one dispatch_entry_one %d 16\n' "$((0x43414c4c524f4c45))" >"$work/specs.txt"
printf 'syscall/dispatch_entry_two dispatch_entry_two %d 47\n' "$((0x43414c4c524f4c46))" >>"$work/specs.txt"
"$work/emit" measure "$work/dispatch.bpf.o" "$object_id" "$provider_type" \
	"$schema" "$call_abi" "$contract" "$prototype" 24 192 \
	"$work/package.json" "$work/specs.txt"
"$work/emit" emit "$work/dispatch.bpf.o" "$object_id" "$provider_type" \
	"$schema" "$call_abi" "$contract" "$prototype" 24 192 \
	"$work/routes.txt" "$work/caller.manifest.bin" "$work/package.json" \
	"$work/specs.txt"
cat "$work/routes.txt"
# The package publisher's request size and its declared context envelope are
# both a 40-byte header plus one 16-byte role record per published role, so the
# verifier's bound on its request pointer is the exact package size rather than
# a guess.  The role count is the number of measured entries in the manifest.
role_count=$(wc -l <"$work/specs.txt")
test "$role_count" -ge 1
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -I"$root/components/include" \
	-Wall -Wextra -Werror -DEBPFOS_PUBLISH_ROLE_COUNT="$role_count" \
	-c "$tests/publisher-dispatch.bpf.c" -o "$work/publisher.bpf.o"
printf 'PUBLISHER_CONTEXT role_count=%s bytes=%s\n' \
	"$role_count" "$((40 + role_count * 16))"

# The caller and publisher identities are measured by the same loader builder,
# because the kernel re-measures the loaded image at seal time and compares.
caller_identity=$("$work/emit" identity "$work/caller-dispatch.bpf.o" \
	"$object_id" "$provider_type" "$schema" "$call_abi" "$contract" \
	"$prototype" 24 192 syscall/ebpfos_dispatch_caller \
	ebpfos_executor_import_manifest bpf_ebpfos_executor_root_call \
	"$call_id" 0)
publisher_identity=$("$work/emit" identity "$work/publisher.bpf.o" \
	"$object_id" "$provider_type" "$schema" "$call_abi" "$contract" \
	"$prototype" 24 192 syscall/ebpfos_executor_root_publish \
	ebpfos_executor_root_manifest bpf_ebpfos_executor_root_publish \
	"$publish_id" 0)
caller_insns=$(printf '%s' "$caller_identity" | awk '{print $2}')
caller_digest=$(printf '%s' "$caller_identity" | awk '{print $3}')
publisher_insns=$(printf '%s' "$publisher_identity" | awk '{print $2}')
publisher_digest=$(printf '%s' "$publisher_identity" | awk '{print $3}')
test -n "$caller_insns" && test -n "$publisher_insns"

python3 "$tests/build-dispatch-package.py" --objects "$work" \
	--output "$work/package" --cert "$cert" --key "$key" \
	--call-btf-id "$call_id" --publish-btf-id "$publish_id" \
	--import-manifest "$work/caller.manifest.bin" \
	--package-manifest "$work/package.json" \
	--caller-insns "$caller_insns" --caller-digest "$caller_digest" \
	--publisher-insns "$publisher_insns" \
	--publisher-digest "$publisher_digest"

cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DDISPATCH_CALL_BTF_ID="$call_id" -DDISPATCH_PUBLISH_BTF_ID="$publish_id" \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$tests/runner-dispatch.c" "$root/cmd/ebpfos-elf.c" \
	"$root/cmd/ebpfos-package.c" "$root/cmd/ebpfos-json.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$work/runner"

mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/dispatch"
cp /bin/busybox "$work/root/bin/"
cp "$work/runner" "$work/root/bin/runner"
cp "$work/dispatch.bpf.o" "$work/publisher.bpf.o" "$work/root/opt/dispatch/"
cp "$work/caller-dispatch.bpf.o" "$work/root/opt/dispatch/caller.bpf.o"
cp "$work/package"/* "$work/root/opt/dispatch/"
printf '#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n/bin/runner\nstatus=$?\nsync\n/bin/busybox reboot -f\nexit "$status"\n' >"$work/root/init"
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"

# Capture the serial console and decide on explicit protocol tokens.  The guest
# reboots itself, so QEMU's exit status is 0 whether the runner passed or failed;
# requiring the success token and every negative token is what makes this an
# authentic gate rather than a launch check.
console=$work/console.log
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$console" 2>&1
status=$?
sed -n '/IDENT\|LOADED\|ROUTE\|REJECT\|REPLACE\|publish\|seal \|caller\|DISPATCH_PASS\|DISPATCH_FAIL\|Key was rejected\|rolled\|rollback/p' \
	"$console"
fail() {
	printf 'COMPONENT_PACKAGE_DISPATCH_KVM_FAIL %s\n' "$1"
	sed -n '/LOADED publisher/,$p' "$console" | tail -25
	exit 1
}
[ "$status" -eq 0 ] || [ "$status" -eq 124 ] || fail "qemu_status=$status"
grep -q COMPONENT_PACKAGE_DISPATCH_PASS "$console" || fail "no_pass_token"
grep -q 'REJECT unserved=ENOENT entered=0' "$console" || fail "no_negative_token"
grep -q 'REPLACE_REFUSED epoch=1' "$console" || fail "no_rollback_token"
grep -q COMPONENT_PACKAGE_DISPATCH_FAIL "$console" && fail "guest_reported_fail"
printf 'COMPONENT_PACKAGE_DISPATCH_KVM_PASS\n'
