# BPF signed loads depend on the code-generation CPU

LLVM18 with `llc -mtriple=bpf -mcpu=v3` emits an unsigned load and two shifts
for a signed load. In the recorded probe, setting `"target-cpu"="v4"` on the
LLVM function does not change that output. Selecting `-mcpu=v4` on the actual
code-generation command emits the standard signed-load instruction.

The existing L1 verifier checks MEMSX through `check_load_mem`; its x86 JIT
already emits MOVSX, retaining the same probe-memory protection when needed.
Changing the compiler target needs no JIT or verifier patch. Freeze the actual
CPU alongside the recipe and include it in the existing offline compilation
key; legacy receipts and resumptions retain v3 rather than changing silently.

[Signed-load family and original-body evidence](../../experiments/p-asm-files/bpf-v4-signed-20261016/analysis.md):
65,542 inputs /131,084 real KVM BPF/native comparisons match, including all
byte/halfword bit patterns and sampled/edge word values. The family JIT drops
22→16 instructions and83→60 bytes. Both ISAs reject a scalar-derived memory
pointer. The original `prio_changed_stop` loses two BPF instructions while its
NULL/error paths remain. These are code-size and family execution results,
not new original admission or near-native timing evidence.

Raw: `results/p-bpf-v4-signed-20261016/`; the exact CPU-attribute probe and
both emitted outputs are retained there. Canonical inputs stay borrowed.
