#!/bin/sh
# SPDX-License-Identifier: MIT
#
# A KOperation provider is named twice in a request: by the header field the
# runtime reads and by the imm of the call instruction the verifier reads.
# Both are resolved against one kernel, so a kernel-identity refresh that
# updates only the header produces a request that the compiler service must
# refuse -- and, because the sequence check reports only its phase, one whose
# refusal used to say nothing about which of the two names is stale.
#
# This is the regression for that refusal naming the disagreement.  It needs no
# KVM: the check runs before any bpf(2) call, so the static service binary
# refuses on the host.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
COMPILER=${1:?upstream JIT compiler required}
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM

# Ids are arbitrary here; the point is that the two names disagree, not what
# either resolves to.  A request the service accepts this far has to carry a
# real bounded-memset KOperation, so it is generated, not written by hand.
python3 "$ROOT/tests/upstream-jit-relocations/make_request.py" \
	--kfunc-btf-id 32741 --object-btf-id 34342 --memset-btf-id 31969 \
	--output "$STAGE/request"

python3 - "$STAGE/request/upstream-jit-request.bin" "$STAGE/desynced.bin" <<'PY'
import struct, sys

source, target = sys.argv[1], sys.argv[2]
data = bytearray(open(source, 'rb').read())
# offsetof(struct upstream_jit_request, bounded_memory_kop_btf_id), between the
# count and payload fields the service pins with _Static_assert.
header_field = 2308
assert struct.unpack_from('<I', data, header_field)[0] == 31969
struct.pack_into('<I', data, header_field, 23565)   # the other kernel's id
open(target, 'wb').write(bytes(data))
PY

# The coherent request gets past the sequence check (it stops later, at the
# arena map, which needs the guest kernel) and says nothing about ids.
if "$COMPILER" "$STAGE/request/upstream-jit-request.bin" "$STAGE/artifact.bin" 2>&1 |
		grep -q 'KOP_CALL_ID_MISMATCH'; then
	echo "coherent request reported a mismatch" >&2
	exit 1
fi

"$COMPILER" "$STAGE/desynced.bin" "$STAGE/artifact.bin" > "$STAGE/out" 2>&1 || true
grep -q 'phase=bounded-memory-kop-sequence' "$STAGE/out"
grep -q 'EBPFOS_UPSTREAM_JIT_KOP_CALL_ID_MISMATCH kind=bounded-memory' "$STAGE/out"
grep -q 'call_imm=31969 header_btf_id=23565' "$STAGE/out"
printf '%s\n' 'EBPFOS_KOP_CALL_ID_MISMATCH_PASS'
