# Signed probe-load modes survived exported bytecode

The [narrow signed-load prototype](../../experiments/proto/narrow-signed-faults/README.md)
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

The existing [dump-mode lesson](translated-bytecode-load-modes.md) described
unsigned normalization. Extending that observation to every load mode would
misread these signed exports. Keep compiler objects, verifier state,
exported bytecode and native text distinct when deciding what executes.
The new opcodes neither supply object lifetime nor preserve native
initialized-register and fault-status observations; those remain P4
obligations in [design.md](../design.md).

Raw: `results/px3-narrow-signed-faults-20261010-01/`; committed opcode
and execution extracts are next to the prototype README. No product compiler,
verifier or JIT was changed.
