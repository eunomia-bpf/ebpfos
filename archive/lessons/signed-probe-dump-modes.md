# Signed probe-load modes survived exported bytecode

Unsigned and signed fault-protected BPF loads need not export the same instruction mode. Generalizing unsigned dump normalization to signed loads can misidentify what the JIT executed and still says nothing about preserving the source's fault status.

## What happened

On 2026-10-10 [0a827ae8](https://github.com/eunomia-bpf/ebpfos/commit/0a827ae8) recorded the signed-load control below. Its [execution CSV](../../experiments/proto/archive/native-abi/narrow-signed-faults/measurements.csv) and [opcode CSV](../../experiments/proto/archive/native-abi/narrow-signed-faults/load-modes.csv) retain the values, counts and representation differences.

The [narrow signed-load prototype](../../experiments/proto/archive/native-abi/narrow-signed-faults/analysis.md)
compared Clang 18 BPF v3/v4 loads against native x86 instructions in real
KVM. All sixteen components admitted; 6,656 compiled reads included 2,432
actual kernel guard-page or crossing faults. Signed v4 loads extended mapped
negative values correctly and returned zero on these faults. They saved two
BPF instructions relative to v3's load and two shifts, while retaining the
same absence of a source fault flag.

Its object input and verifier trace used signed-load opcodes
`0x91/0x89/0x81` for byte/halfword/word. The exported admitted instructions
at the same field-load locations instead contained `0x51/0x49/0x41`, the
internal `BPF_PROBE_MEMSX` forms. Saved JIT text contained MOVSX loads;
actual inaccessible addresses recovered with zero. In contrast, unsigned
probe loads were normalized to ordinary memory modes in the public dump.
The running image is recorded as `7.1.8-00269-gb809cfaaf37b-dirty`; this
observation is about that image's stock load/dump handling, not all kernels.

## Root cause

The existing [dump-mode lesson](translated-bytecode-load-modes.md) described
unsigned normalization. Extending that observation to every load mode would
misread these signed exports. Keep compiler objects, verifier state,
exported bytecode and native text distinct when deciding what executes.
The new opcodes neither supply object lifetime nor preserve native
initialized-register and fault-status observations; those remain P4
obligations in [design.md](../../docs/design.md).

## Options and trade-offs

The BPF v3 narrow signed form uses a load plus two shifts; v4 uses one signed load and saved two instructions in these complete components. Both preserved mapped sign extension and recovered these actual faults with zero, so neither supplies the native sentinel and separate flag. Selecting v4 can reduce code where supported, but requires the real compiler/kernel target and does not establish cycle savings. Inferring all modes from one exported opcode is cheap but contradicted by this control. Comparing compiler objects, verifier logs, exported code, JIT text and actual fault outcomes costs diagnostic work and supports [Design P1/P4](../../docs/design.md) without altering stock semantics.

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/narrow-signed-faults/analysis.md) and [dump implementation](../../kernel/kernel/bpf/syscall.c) distinguish the representations. [Design P4](../../docs/design.md) owns source exception fidelity, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns actual execution claims. This bounded observation adds no product lowering rule or lifetime authority.

## Notice it early

Inspect signed and unsigned byte/halfword/word loads separately, using mapped negative values and genuinely faulting addresses. Save object and exported opcodes at the same relocated field offsets, plus native text. Check value and status independently; a correct sign-extended mapped result does not test the fault continuation.

## Related lessons

[Unsigned dump normalization](translated-bytecode-load-modes.md), [source fault semantics](fault-semantics.md), [SMAP before fixup](../../docs/dev/lessons/smap-before-exception-fixup.md), [placed fault metadata](jit-fault-fixup-placement.md).

Raw: `results/px3-narrow-signed-faults-20261010-01/`; committed opcode
and execution extracts are next to the prototype README. No product compiler,
verifier or JIT was changed.
