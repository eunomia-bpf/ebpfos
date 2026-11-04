#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Reuse a matched L7/L8 kernel; one F7 module build, never another kernel link.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
: "${F7_KERNEL_SOURCE:?matched kernel source}"
: "${F7_KERNEL_BUILD:?matched kernel output}"
: "${F7_INPUTS:?durable /workspaces/formal-inputs/f7}"
: "${LIBBPF_A:?matched libbpf archive}"
F7_KERNEL_BTF=${F7_KERNEL_BTF:-$F7_KERNEL_BUILD/vmlinux}
F7_KERNEL_IMAGE=${F7_KERNEL_IMAGE:-$F7_KERNEL_BUILD/arch/x86/boot/bzImage}
PAHOLE=${PAHOLE:-pahole}
mkdir -p "$F7_INPUTS/build" "$F7_INPUTS/contracts"
cp "$ROOT/runtime/tests/state_contract_fixture.c" "$ROOT/runtime/tests/state_contract_fixture.h" \
 "$ROOT/runtime/tests/state_contract_methods.c" "$F7_INPUTS/build/"
printf 'obj-m += f7_fixture.o\nf7_fixture-y := state_contract_fixture.o state_contract_methods.o\nccflags-y += -fno-lto\n' > "$F7_INPUTS/build/Makefile"
make -C "$F7_KERNEL_SOURCE" O="$F7_KERNEL_BUILD" M="$F7_INPUTS/build" LLVM=-18 PAHOLE="$PAHOLE" \
 PAHOLE_FLAGS='-j2 --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs,attributes,global_var' -j2 modules
python3 "$ROOT/tools/compiler.py" effects build-state-contract "$F7_INPUTS/state-reader"
python3 - "$F7_INPUTS" "$F7_KERNEL_BTF" <<'PY'
import json
from pathlib import Path
import shlex
import subprocess
import sys
inputs, btf = map(Path, sys.argv[1:])
work = inputs / 'build'
line = (work / '.state_contract_methods.o.cmd').read_text().splitlines()[0]
args = shlex.split(line.split(' := ', 1)[1].split(';', 1)[0])
args[args.index('-o') + 1] = str(inputs / 'source.bc')
args.append('-emit-llvm')
subprocess.run(args, cwd=work, check=True)
for obj, field, protocol, meaning in [
    ('inode', 'i_generation', 'inode_lock held; live inode reference', 'ext4 inode generation number'),
    ('sock', 'sk_priority', 'lock_sock held; live sock reference', 'Linux socket priority')]:
    for version in ['old', 'good', 'bad']:
        name = obj + '_' + version
        spec = dict(symbol=name, object='shared-' + obj, record=obj,
                    protocol=protocol, functions=['f7_' + name],
                    fields=[dict(name=field, meaning=meaning, minimum='0',
                                 maximum='7' if version == 'old' else '15')])
        path = inputs / 'contracts' / (name + '.spec.json')
        path.write_text(json.dumps(spec, indent=2) + '\n')
        command = [str(inputs / 'state-reader'), '--input', str(inputs / 'source.bc'),
                   '--btf', str(btf), '--spec', str(path)]
        subprocess.run(command + ['--output', str(inputs / 'contracts' / (name + '.h'))], check=True)
        subprocess.run(command + ['--json-output', '--output', str(inputs / 'contracts' / (name + '.json'))], check=True)
PY
clang-18 -D__EXPORTED_HEADERS__ -O2 -g -static -Wall -Wextra -Werror \
 -I "$F7_KERNEL_SOURCE/include/uapi" -I "$F7_KERNEL_BUILD/include/generated/uapi" \
 -I "$F7_KERNEL_SOURCE/tools/lib" -I "$F7_INPUTS/contracts" -I "$ROOT/runtime/link" \
 "$ROOT/verifier/runtime/tests/state_contract_check.c" "$ROOT/verifier/runtime/link/state_contract.c" \
 "$ROOT/verifier/runtime/link/state_admission.c" "$ROOT/runtime/link/kernel_rule.c" \
 "$ROOT/runtime/link/entry_bpf.c" "$LIBBPF_A" -lelf -lz -lzstd -o "$F7_INPUTS/controller"
cp "$F7_INPUTS/build/f7_fixture.ko" "$F7_INPUTS/fixture.ko"
ln -sf "$F7_KERNEL_IMAGE" "$F7_INPUTS/bzImage"
