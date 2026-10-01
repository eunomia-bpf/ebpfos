#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL_OUT=${1:?compiler kernel output required}
COMPILER=${2:?upstream JIT compiler required}
REQUEST_DIR=${3:?upstream JIT request directory required}
RESULT_DIR=${4:?result directory required}
if [ "$#" -ne 4 ] && [ "$#" -ne 8 ]; then
	echo "usage: $0 KERNEL_OUT COMPILER REQUEST_DIR RESULT_DIR [INPUT1 EXPECTED1 INPUT2 EXPECTED2]" >&2
	exit 2
fi
BUSYBOX=${BUSYBOX:-/usr/bin/busybox}
QMEM=${QMEM:-16384M}
BZIMAGE="$KERNEL_OUT/arch/x86/boot/bzImage"
VMLINUX="$KERNEL_OUT/vmlinux"
REQUEST="$REQUEST_DIR/upstream-jit-request.bin"
REQUEST_MANIFEST="$REQUEST_DIR/upstream-jit-request.manifest.json"
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-upstream-jit-kvm.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM

test -c /dev/kvm
test -s "$VMLINUX"
test -s "$BZIMAGE"
test -x "$COMPILER"
test -s "$REQUEST"
test -s "$REQUEST_MANIFEST"
test -x "$BUSYBOX"
test ! -e "$RESULT_DIR"

# The request's kfunc BTF ids name types in one specific vmlinux. Booting a
# different kernel resolves them to different functions and the program is
# rejected at load with "kfunc btf_id N is not registered as a KOperation",
# after a full boot. Refuse here instead of spending one.
REQUEST_VMLINUX=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["inputs"].get("llvm_pointer_provenance_vmlinux_sha256") or "")' "$REQUEST_MANIFEST")
if [ -n "$REQUEST_VMLINUX" ]; then
	ACTUAL_VMLINUX="sha256:$(sha256sum "$VMLINUX" | cut -d' ' -f1)"
	if [ "$REQUEST_VMLINUX" != "$ACTUAL_VMLINUX" ]; then
		echo "upstream JIT request was built against $REQUEST_VMLINUX" >&2
		echo "but this gate boots $ACTUAL_VMLINUX" >&2
		echo "rebuild the successor image against the booting kernel" >&2
		exit 1
	fi
fi

# Matching that sha only proves the request is labelled with this kernel, not
# that the ids inside it came from this kernel. The 65ff request records the
# placement vmlinux correctly and still carries bounded_memory_kop_btf_id
# 23565, which is the compiler kernel's id and a FUNC_PROTO here, so the load
# dies at instruction 0 with "kernel btf_id 23565 is not a function" after a
# full boot. Check the ids themselves against the BTF of the vmlinux actually
# being booted.
KFUNC_IDENTITY="$ROOT/tests/target-upstream-jit-request/upstream_repro_kfunc_btf_identity.py"
if [ -r "$KFUNC_IDENTITY" ]; then
	if ! python3 "$KFUNC_IDENTITY" "$REQUEST" "$VMLINUX" >&2; then
		echo "upstream JIT request carries a kfunc BTF id that is not a" >&2
		echo "FUNC in the vmlinux this gate boots; repack the request" >&2
		echo "against that kernel" >&2
		exit 1
	fi
fi
for required in \
	CONFIG_SMP=y CONFIG_BPF_SYSCALL=y CONFIG_BPF_JIT=y \
	CONFIG_BPF_JIT_ALWAYS_ON=y CONFIG_DEBUG_INFO_BTF=y \
	CONFIG_BLK_DEV_INITRD=y CONFIG_BINFMT_ELF=y CONFIG_BINFMT_SCRIPT=y \
	CONFIG_SERIAL_8250_CONSOLE=y \
	CONFIG_X86_IOPL_IOPERM=y CONFIG_DEVPORT=y; do
	grep -qx "$required" "$KERNEL_OUT/.config" || {
		# The guest returns its compiler result through the isa-debug-exit
		# port, which userspace may only claim with I/O-port privilege and
		# the port device present.  Without them the guest can only report
		# the absent channel after a full boot, so refuse the run instead.
		echo "upstream JIT compiler kernel lost $required" >&2
		exit 2
	}
done
nr_cpus=$(sed -n 's/^CONFIG_NR_CPUS=//p' "$KERNEL_OUT/.config")
case "$nr_cpus" in
	''|*[!0-9]*)
		echo "upstream JIT compiler kernel has invalid CONFIG_NR_CPUS" >&2
		exit 2
		;;
esac
if [ "$nr_cpus" -lt 4 ]; then
	echo "upstream JIT compiler kernel supports fewer than four CPUs" >&2
	exit 2
fi
if grep -qx 'CONFIG_EBPFOS=y' "$KERNEL_OUT/.config"; then
	echo "upstream JIT compiler kernel includes donor control-plane policy" >&2
	exit 2
fi

mkdir -p "$STAGE/root/bin" "$STAGE/root/opt/ebpfos" \
	"$STAGE/root/tmp" "$RESULT_DIR"
cp "$BUSYBOX" "$STAGE/root/bin/busybox"
cp "$COMPILER" "$STAGE/root/bin/ebpfos-upstream-jit-compiler"
cc -O2 -static -Wall -Wextra -Werror \
	"$ROOT/tests/component-call-execution/guest-debug-exit.c" \
	-o "$STAGE/root/bin/guest-debug-exit"
cp "$REQUEST" "$STAGE/root/opt/ebpfos/upstream-jit-request.bin"
if [ "$#" -eq 8 ]; then
	for value in "$5" "$6" "$7" "$8"; do
		case "$value" in ''|*[!0-9]*) echo "scalar test values must be decimal" >&2; exit 2 ;; esac
	done
	printf '%s %s %s %s\n' "$5" "$6" "$7" "$8" >"$STAGE/root/opt/ebpfos/test-scalar"
fi
cat >"$STAGE/root/init" <<'EOF'
#!/bin/busybox sh
# The kernel probes the PS/2 controller asynchronously and prints to this same
# UART.  A probe line landing inside the base64 artifact block corrupts the
# decoded bytes, so quiesce the kernel console before emitting any output.
/bin/busybox dmesg -n 1 2>/dev/null || true
ulimit -l unlimited >/dev/null 2>&1 || true
artifact=/tmp/upstream-jit-artifact.bin
set --
if [ -s /opt/ebpfos/test-scalar ]; then
	read input1 expected1 input2 expected2 </opt/ebpfos/test-scalar
	set -- --test-scalar "$input1" "$expected1" "$input2" "$expected2"
fi
if /bin/ebpfos-upstream-jit-compiler \
	/opt/ebpfos/upstream-jit-request.bin "$artifact" "$@"; then
	set -- $(/bin/busybox sha256sum "$artifact")
	bytes=$(/bin/busybox wc -c <"$artifact")
	echo "EBPFOS_UPSTREAM_JIT_ARTIFACT_BEGIN bytes=$bytes sha256=$1"
	/bin/busybox base64 "$artifact"
	echo EBPFOS_UPSTREAM_JIT_ARTIFACT_END
	echo EBPFOS_UPSTREAM_JIT_COMPILER_KVM_GUEST_PASS
	code=0
else
	code=$?
	echo "EBPFOS_UPSTREAM_JIT_COMPILER_KVM_GUEST_FAIL exit=$code"
	/bin/busybox dmesg | /bin/busybox grep -i -E 'out of memory|killed process|oom' || true
fi
/bin/busybox sync
/bin/guest-debug-exit "$code"
echo EBPFOS_ISA_DEBUG_EXIT_RETURNED
/bin/busybox poweroff -f
EOF
chmod 0755 "$STAGE/root/init" "$STAGE/root/bin/busybox" \
	"$STAGE/root/bin/ebpfos-upstream-jit-compiler" \
	"$STAGE/root/bin/guest-debug-exit"
find "$STAGE/root" -exec touch -h -d '@0' {} +
(cd "$STAGE/root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0 --reproducible \
	>"$STAGE/initramfs.cpio")

parent_sha=$(git -C "$ROOT" rev-parse HEAD)
kernel_sha=$(git -C "$ROOT/kernel" rev-parse HEAD)
parent_dirty=false
kernel_dirty=false
test -z "$(git -C "$ROOT" status --porcelain --untracked-files=all)" || \
	parent_dirty=true
test -z "$(git -C "$ROOT/kernel" status --porcelain --untracked-files=all)" || \
	kernel_dirty=true
config_sha=$(sha256sum "$KERNEL_OUT/.config" | awk '{print $1}')
vmlinux_sha=$(sha256sum "$VMLINUX" | awk '{print $1}')
bzimage_sha=$(sha256sum "$BZIMAGE" | awk '{print $1}')
compiler_sha=$(sha256sum "$COMPILER" | awk '{print $1}')
request_sha=$(sha256sum "$REQUEST" | awk '{print $1}')
manifest_sha=$(sha256sum "$REQUEST_MANIFEST" | awk '{print $1}')
initramfs_sha=$(sha256sum "$STAGE/initramfs.cpio" | awk '{print $1}')
cat >"$RESULT_DIR/command.txt" <<EOF
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m $QMEM -device isa-debug-exit,iobase=0xf4,iosize=0x01 -kernel $BZIMAGE -initrd initramfs.cpio -append console=ttyS0\ panic=-1\ rdinit=/init -nographic -no-reboot
EOF
cat >"$RESULT_DIR/identity.txt" <<EOF
parent_sha=$parent_sha
kernel_sha=$kernel_sha
parent_dirty=$parent_dirty
kernel_dirty=$kernel_dirty
config_sha256=$config_sha
vmlinux_sha256=$vmlinux_sha
bzimage_sha256=$bzimage_sha
compiler_sha256=$compiler_sha
request_sha256=$request_sha
request_manifest_sha256=$manifest_sha
initramfs_sha256=$initramfs_sha
cpus=4
acceleration=KVM
compiler_authority=upstream-linux-verifier-x86_64-jit
donor_assisted=true
zero_donor=false
EOF
cp "$REQUEST_MANIFEST" "$RESULT_DIR/upstream-jit-request.manifest.json"

set +e
timeout 900 qemu-system-x86_64 \
	-enable-kvm -cpu host -smp 4 -m $QMEM \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$BZIMAGE" -initrd "$STAGE/initramfs.cpio" \
	-append 'console=ttyS0 panic=-1 rdinit=/init' \
	-nographic -no-reboot \
	>"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
code=$?
set -e

clean_log="$STAGE/stdout.clean"
tr -d '\r' <"$RESULT_DIR/stdout.log" >"$clean_log"
if [ $((code & 1)) -ne 1 ]; then
	printf 'status=failed phase=guest-exit-channel exit=1 qemu_exit=%s\n' \
		"$code" >"$RESULT_DIR/status.txt"
	exit 1
fi
guest_status=$(((code - 1) / 2))
if [ "$guest_status" -ne 0 ] ||
	grep -Fq 'EBPFOS_UPSTREAM_JIT_COMPILER_KVM_GUEST_FAIL' "$clean_log" ||
	grep -Eq '^R[0-9]+ invalid mem access ' "$clean_log" ||
	! grep -Eq 'smp: Brought up 1 node, 4 CPUs|smpboot: Total of 4 processors activated' \
	"$clean_log" ||
	! grep -Fq 'EBPFOS_UPSTREAM_JIT_COMPILER_KVM_GUEST_PASS' "$clean_log"; then
	printf 'status=failed phase=guest-or-qemu exit=1 qemu_exit=%s guest_exit=%s\n' \
		"$code" "$guest_status" >"$RESULT_DIR/status.txt"
	exit 1
fi
metadata=$(sed -n 's/^EBPFOS_UPSTREAM_JIT_ARTIFACT_BEGIN //p' "$clean_log")
test "$(printf '%s\n' "$metadata" | wc -l)" -eq 1
expected_bytes=$(printf '%s\n' "$metadata" | sed -n 's/^bytes=\([0-9][0-9]*\) sha256=[0-9a-f]\{64\}$/\1/p')
expected_sha=$(printf '%s\n' "$metadata" | sed -n 's/^bytes=[0-9][0-9]* sha256=\([0-9a-f]\{64\}\)$/\1/p')
test -n "$expected_bytes"
test -n "$expected_sha"
sed -n '/^EBPFOS_UPSTREAM_JIT_ARTIFACT_BEGIN /,/^EBPFOS_UPSTREAM_JIT_ARTIFACT_END$/p' \
	"$clean_log" | sed '1d;$d' | base64 -d \
	>"$RESULT_DIR/upstream-jit-artifact.bin"
actual_bytes=$(wc -c <"$RESULT_DIR/upstream-jit-artifact.bin")
actual_sha=$(sha256sum "$RESULT_DIR/upstream-jit-artifact.bin" | awk '{print $1}')
if [ "$actual_bytes" -ne "$expected_bytes" ] || \
	[ "$actual_sha" != "$expected_sha" ]; then
	printf 'status=failed exit=%s\n' "$code" >"$RESULT_DIR/status.txt"
	exit 1
fi
if ! python3 - "$ROOT" "$RESULT_DIR" "$REQUEST" "$actual_sha" <<'PY'
import hashlib, json, pathlib, sys
root, result, request = map(pathlib.Path, sys.argv[1:4])
sys.path.insert(0, str(root / "tools/component-gen"))
from upstream_jit_artifact import read_artifact
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
artifact = read_artifact(
    (result / "upstream-jit-artifact.bin").read_bytes(), request.read_bytes(),
    artifact_sha256=sys.argv[4],
    verifier_source_sha256=sha(root / "kernel/kernel/bpf/verifier.c"),
    jit_source_sha256=sha(root / "kernel/arch/x86/net/bpf_jit_comp.c"))
(result / "upstream-jit-export.json").write_text(json.dumps({
    "artifact_sha256": artifact.sha256,
    "request_sha256": artifact.request_sha256,
    "cpu_features": artifact.cpu_features,
    "translated_bytes": len(artifact.translated_bpf),
    "functions": [{"compiler_address": function.address,
                   "offset": function.offset, "bytes": len(function.code),
                   "sha256": hashlib.sha256(function.code).hexdigest()}
                  for function in artifact.functions],
    "scope": "compiler-export-only; guest addresses require runtime admission",
    "execution_ready": False,
}, indent=2) + "\n")
# The export above authenticates the bytes; this binds them to the request's own
# call sites so the runtime image builder has a consumable answer to "is what
# upstream verified the code this image defers to it", instead of no consumer at
# all. It records projected sites honestly and never claims execution.
import upstream_jit_binding
manifest_path = request.with_name("upstream-jit-request.manifest.json")
program_path = request.with_name("program.bpf.bin")
if manifest_path.exists() and program_path.exists():
    manifest_bytes = manifest_path.read_bytes()
    report = upstream_jit_binding.bind(
        json.loads(manifest_bytes), program_path.read_bytes(),
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        artifact=(result / "upstream-jit-artifact.bin").read_bytes(),
        request=request.read_bytes(), artifact_sha256=sys.argv[4],
        verifier_source_sha256=sha(root / "kernel/kernel/bpf/verifier.c"),
        jit_source_sha256=sha(root / "kernel/arch/x86/net/bpf_jit_comp.c"))
else:
    report = {"artifact_kind": "ebpfos-upstream-jit-binding", "format_version": 1,
              "inputs_absent": "the request manifest or packed program was not retained"}
(result / "upstream-jit-binding.json").write_text(
    json.dumps(report, indent=1, sort_keys=True) + "\n")
# The placeable form of the same authenticated bytes: the runtime image builder
# takes --upstream-jit-artifact/--upstream-jit-request and places these functions
# itself, and this record is what says where they went and what still blocks
# entering them.
import upstream_jit_segment
# Placed at the address it already has: the export records the layout and the
# relocation outcome without moving anything. A consumer that places it
# elsewhere supplies its own base and its own bindings.
origin = min(function.address for function in artifact.functions)
placed = upstream_jit_segment.placement(artifact, image_base=origin)
(result / "upstream-jit-native.bin").write_bytes(placed["bytes"])
(result / "upstream-jit-native.json").write_text(
    json.dumps(placed["record"], indent=1, sort_keys=True) + "\n")
PY
then
	printf 'status=failed phase=artifact-read exit=%s\n' "$code" >"$RESULT_DIR/status.txt"
	exit 1
fi
printf 'status=completed exit=%s guest_exit=%s artifact_bytes=%s artifact_sha256=%s\n' \
	"$code" "$guest_status" "$actual_bytes" "$actual_sha" >"$RESULT_DIR/status.txt"
printf '%s\n' \
	"EBPFOS_UPSTREAM_JIT_COMPILER_KVM_PASS cpus=4 acceleration=KVM artifact_bytes=$actual_bytes artifact_sha256=$actual_sha result=$RESULT_DIR"
