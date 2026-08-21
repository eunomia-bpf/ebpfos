#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
matrix="$root/contracts/platform/x86_64-kvm-virtio.mvp.json"
generator="$root/tools/component-gen/typed_root_gen.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-mvp-root.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

compile_python()
{
	python3 -c 'import pathlib,sys; compile(pathlib.Path(sys.argv[1]).read_text(), sys.argv[1], "exec")' "$1"
}

compile_python "$generator"
python3 "$generator" generate --matrix "$matrix" --output "$temporary/one"
python3 "$generator" verify --matrix "$matrix" --output "$temporary/one"
python3 "$generator" generate --matrix "$matrix" --output "$temporary/two"
diff -ru "$temporary/one" "$temporary/two"

python3 - "$matrix" "$temporary/one" <<'PY'
import json
import pathlib
import sys

matrix = json.loads(pathlib.Path(sys.argv[1]).read_text())
package = pathlib.Path(sys.argv[2])
descriptor = json.loads((package / "mvp-root.descriptor.json").read_text())
manifest = json.loads((package / "mvp-root.manifest.json").read_text())
by_id = {role["id"]: role for role in matrix["roles"]}
assert manifest["role_upgrade_allowed"] is False
assert manifest["runtime_root_publication"] == "registry-transaction-only"
assert manifest["verifier_admission"] == "required-unproved"
assert manifest["admission_binding"] == "not-implemented"
assert descriptor["transaction"]["authority_source"] == \
    "active-authority-union-staged-grant"
assert descriptor["transaction"]["admission_binding"] == "not-implemented"
assert descriptor["transaction"]["staged_grant_provenance"] == "test-harness"
assert descriptor["transaction"]["reader_visibility"] == \
    "same-map-value-bpf-spin-lock"
assert len(descriptor["roles"]) == 8
assert all(not pathlib.Path(by_id[role["id"]]["artifact"]["path"]).exists()
           for role in descriptor["roles"])
PY

cp "$temporary/one/mvp-root.manifest.json" "$temporary/bad-manifest.json"
python3 - "$temporary/bad-manifest.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
value = json.loads(path.read_text())
value["role_upgrade_allowed"] = True
path.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
PY
cp "$temporary/bad-manifest.json" "$temporary/one/mvp-root.manifest.json"
if python3 "$generator" verify --matrix "$matrix" --output "$temporary/one"; then
	echo "typed root package accepted a role-upgrade manifest mutant" >&2
	exit 1
fi
cp "$temporary/two/mvp-root.manifest.json" "$temporary/one/mvp-root.manifest.json"

clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$root/components/include" -I"$temporary/one" \
	-Wall -Wextra -Werror \
	-c "$root/components/mvp/root/root_transaction.bpf.c" \
	-o "$temporary/root.bpf.o"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-DEBPFOS_MVP_ROOT_UNSAFE_MUTANT=1 \
	-I"$root/components/include" -I"$temporary/one" \
	-Wall -Wextra -Werror \
	-c "$root/components/mvp/root/root_transaction.bpf.c" \
	-o "$temporary/root-mutant.bpf.o"

llvm-readelf --file-header "$temporary/root.bpf.o" |
	grep -Eq 'Machine:[[:space:]]*(Linux BPF|EM_BPF)'
for section in xdp/ebpfos_mvp_root_transaction xdp/ebpfos_mvp_root_read .maps; do
	llvm-readelf --sections --wide "$temporary/root.bpf.o" |
		grep -Fq " $section "
done
test "$(llvm-readelf --relocations "$temporary/root.bpf.o" |
	awk '/R_BPF_64_64/ && /ebpfos_mvp_active_root/ { count++ }
	     END { print count + 0 }')" -eq 2
canonical_calls=$(llvm-objdump --no-show-raw-insn -d "$temporary/root.bpf.o" |
	awk '/call/ { print $NF }' | LC_ALL=C sort -u | tr '\n' ' ')
test "$canonical_calls" = '0x1 0x5d 0x5e '
mutant_calls=$(llvm-objdump --no-show-raw-insn -d "$temporary/root-mutant.bpf.o" |
	awk '/call/ { print $NF }' | LC_ALL=C sort -u | tr '\n' ' ')
test "$mutant_calls" = '0x1 '
llvm-objdump --no-show-raw-insn \
	--section=xdp/ebpfos_mvp_root_transaction -d \
	"$temporary/root-mutant.bpf.o" | grep -Eq 'goto -0x[0-9a-f]+'

mkdir -p "$temporary/libbpf"
make -s -C "$root/kernel/tools/lib/bpf" OUTPUT="$temporary/libbpf/" -j2
${CC:-cc} -O2 -g -static -pthread -Wall -Wextra -Werror \
	-I"$temporary/one" -I"$root/kernel/tools/lib" \
	-I"$root/kernel/tools/include" -I"$root/kernel/tools/include/uapi" \
	"$root/cmd/ebpfos-mvp-root-test.c" "$temporary/libbpf/libbpf.a" \
	-lelf -lz -lzstd -ldl -o "$temporary/ebpfos-mvp-root-test"
test -x "$temporary/ebpfos-mvp-root-test"

if command -v shellcheck >/dev/null 2>&1; then
	shellcheck "$root/tests/mvp-root/check.sh"
fi
sh -n "$root/scripts/build-native-bpf.sh" \
	"$root/scripts/build-initramfs.sh" "$root/scripts/run-qemu.sh"
printf '%s\n' \
	'MVP_TYPED_ROOT_FOCUSED_PASS roles=8 authority_source=ACTIVE_PLUS_TEST_STAGED admission_binding=NOT_IMPLEMENTED lock=BPF_SPIN_LOCK role_upgrade=0 runtime=KVM_REQUIRED'
