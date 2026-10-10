# Static record dispatch admits with much more work than global dispatch

Factoring dispatch and independently verifying it answer different questions.

## What happened

The [static-dispatch prototype](../../experiments/proto/bpf-loop-four-static-dispatch/README.md)
compares static/global noinline eight-target dispatch in the same bound-40
remainder-last four-visit walk. One real KVM guest runs stock Linux 7.1.8 #10
verifier/JIT/budgets unchanged; Clang 18.1.3/LLVM 18 emits BPF v3 with the same
kernel overflow flag. Both forms admit: global uses 7,018 processed instructions,
total states 177, peak 142, maximum per instruction seven; static uses 919,704,
total 41,760, peak 1,732, maximum 68. Both mark_read counters are zero.

[Static minus global](../../experiments/proto/bpf-loop-four-static-dispatch/proof-delta.csv)
is +912,686 work, +41,583 total states, +1,590 peak and +61 maximum. Both
verifications complete; neither count is capped by a failure. Static has 80,296
work instructions of headroom, global 992,982. All 1,312 admitted BPF and 1,312
separate native checks match the independent oracle over counts 0–40 and four
command patterns. Final snapshots are bounded checks, not proof of every
intermediate write, faults, concurrency or Linux behavior. No timing or WK gain.

Raw: `results/proto-bpf-loop-four-static-dispatch-20261010/`; the reproduced
global control also cites preceding outline-dispatch raw. Linked analyses and
adjacent CSV retain key data; compressed complete compiler/KVM output, stock
logs and public dumps remain.

## Cause and limits of the evidence

[Compiler text](../../experiments/proto/bpf-loop-four-static-dispatch/linkage-code.csv)
is byte-identical for the two entries and the two dispatchers. Dispatcher
relocations match; entry call relocation symbols differ (`.text` versus
`inline_record`). Only normalizing those names for comparison makes the entry
relocation tuples equal. No bytecode is rewritten. [BTF](../../experiments/proto/bpf-loop-four-static-dispatch/btf-functions.csv)
confirms static linkage zero versus global one, each with a 32-bit integer
argument and a 64-bit integer return. Both internally mask the fixture index;
the eight recurrence bodies stay global.

Stock global-call analysis verifies the dispatch independently, while static
calls use caller context. With matching generated code this pair measures the
linkage choice's work gap, consistent with repeated caller-context analysis.
It does not identify one pruning mechanism. Successful level-one logs retain
only statistics and the final recurrence's safe message, not detailed states
or per-function work. The preceding inline form's bound-40 rejection is not
re-run here; its published evidence remains in the preceding report.

## Options and trade-offs

Both entries have 123 slots, 13 branches, seven call sites and a 48-byte frame;
both dispatchers have 32 slots, seven branches, eight call sites and zero-byte
frames. Both load 747 slots and JIT 4,296 total bytes (entry 596, dispatcher 156,
eight recurrence bodies 443 each). Equal sizes do not imply equal machine-code
addresses or cycles. Both emitted call structures derive two BPF-to-BPF calls
per visit, while native dispatch uses tail transfers.

Static factoring alone admits this bound. Global verification leaves much more
room for additional source work. A global must still be safe for its independent
arguments; caller-only facts do not become an independent contract. No fixture
mask is inserted into Linux. The next static rejection boundary remains unmeasured.

## Decision and rule location

Keep this as a prototype fact. [Design](../design.md) owns faithful compilation,
static caller-context versus global verification and unchanged limits;
[AGENTS.md](../../AGENTS.md) owns real execution evidence. No generic lowering
or WK fix follows. [The preceding outlining lesson](px2-global-record-dispatch-admits-with-more-stack.md)
records why the earlier inline/global pair did not isolate linkage;
[the repeated-loop lesson](px2-repeated-loop-proof-work.md) records the same
work-sharing distinction for multiple calls to one simpler loop.

## Notice it early

Match entry and callee compiler bytes, retain relocation and linkage differences,
and measure both completed verification counts. Code factoring may cross a work
boundary without providing the headroom of an independent global contract.
