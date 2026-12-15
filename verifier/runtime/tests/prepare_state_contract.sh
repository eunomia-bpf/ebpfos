#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Reuse a matched L7/L8 kernel; one F7 module build, never another kernel link.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
: "${F7_KERNEL_SOURCE:?matched kernel source}"
: "${F7_KERNEL_BUILD:?matched kernel output}"
: "${F7_INPUTS:?durable /workspaces/formal-inputs/f7}"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
LIBBPF_A=${LIBBPF_A:-$(python3 -c 'from tools import toolchain; print(toolchain.path("libbpf"))')}
uapi=$(dirname "$(dirname "$LIBBPF_A")")/uapi
F7_KERNEL_BTF=${F7_KERNEL_BTF:-$F7_KERNEL_BUILD/vmlinux}
mkdir -p "$F7_INPUTS/build" "$F7_INPUTS/contracts"
F7_INPUTS=$(cd "$F7_INPUTS" && pwd)
sh "$ROOT/verifier/runtime/tests/prepare_contract_module.sh" "$F7_KERNEL_SOURCE" "$F7_KERNEL_BUILD" \
 "$F7_INPUTS/build" f7 state
make -C "$ROOT/verifier" state-reader LIBBPF_A="$LIBBPF_A"
python3 - "$F7_INPUTS" "$F7_KERNEL_BTF" "$ROOT/.build/verifier/state-contract" <<'PY'
import json
from pathlib import Path
import shlex
import subprocess
import sys
inputs, btf, reader = map(Path, sys.argv[1:])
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
        command = [str(reader), '--input', str(inputs / 'source.bc'),
                   '--btf', str(btf), '--spec', str(path)]
        subprocess.run(command + ['--output', str(inputs / 'contracts' / (name + '.h'))], check=True)
        subprocess.run(command + ['--json-output', '--output', str(inputs / 'contracts' / (name + '.json'))], check=True)
PY
clang-18 -D__EXPORTED_HEADERS__ -O2 -g -static -Wall -Wextra -Werror \
 -I "$uapi" -idirafter "$F7_KERNEL_SOURCE/include/uapi" -I "$F7_KERNEL_BUILD/include/generated/uapi" \
 -I "$F7_KERNEL_SOURCE/tools/lib" -I "$F7_INPUTS/contracts" -I "$ROOT/verifier/runtime/link" -I "$ROOT/runtime/link" \
 "$ROOT/verifier/runtime/tests/state_contract_check.c" "$ROOT/verifier/runtime/link/state_contract.c" \
 "$ROOT/verifier/runtime/link/state_admission.c" "$ROOT/runtime/link/kernel_rule.c" \
 "$ROOT/runtime/link/cgroup_rule.c" "$ROOT/runtime/link/entry_bpf.c" "$LIBBPF_A" -lelf -lz -lzstd -o "$F7_INPUTS/controller"
cp "$F7_INPUTS/build/f7_fixture.ko" "$F7_INPUTS/fixture.ko"
ln -sfn "${F7_KERNEL_IMAGE:-$F7_KERNEL_BUILD/arch/x86/boot/bzImage}" "$F7_INPUTS/bzImage"
