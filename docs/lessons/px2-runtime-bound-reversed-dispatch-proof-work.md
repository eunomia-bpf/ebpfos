# A runtime bound reversed a dispatch hint's verifier-work saving

The [PX2 batch-length prototype](../../experiments/proto/bpf-dispatch-batch-size/README.md)
used the same six loaded BPF programs at 64, 128 and 256 records per entry.
An added scalar gave the loop bound `(records_minus_one & 255) + 1`;
ordinary LLVM 18 lowered it to a countdown. Clang 18.1.3/BPF v3 and the
unchanged canonical Linux 7.1.8 stock verifier/JIT ran in one KVM guest.
All six programs admitted within the unchanged 1,000,000 instruction budget.
7,272 timed BPF batches and 1,212 separately run untimed native C batches
matched a single-step oracle on sums, final observed field and unchanged
input/length fields. No native cycles or Linux functions were measured.

The entry dispatched over eight targets with an original tree, an unhinted
Boolean target-0 guard, or a probability-0.890625 hinted guard. Bodies were
inline/shared eight-step recurrences with volatile writes, masked counts
0–127; measured counts were 0 or 112. Only hints retained optimized switch
weights. Tree and guard unlinked entry bytes and ten relocations matched.
Hinted entries changed branch/call ordering and relocations while preserving
all entry sizes: 47 ELF slots, 45 instructions, nine conditional branches,
eight direct calls and 242 JIT bytes. Inline complete programs all had
639 slots/3,786 JIT bytes; shared all had 483 slots/2,749 bytes.

The [preceding constant-bound control](../../experiments/proto/bpf-dispatch-warmup/admission.csv)
had 636/480 slots and a 256-record entry bound. It processed
39,602/36,941 instructions for inline/shared tree or guard, versus
31,111/28,450 for hints: an 8,491-instruction saving in each style.
The new [runtime-bound admissions](../../experiments/proto/bpf-dispatch-batch-size/admission.csv)
reversed this relation:

| Style | Tree/guard processed | Hint processed | Hint minus guard | Tree/guard states | Hint states | Tree/guard peak | Hint peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| Inline | 35,511 | 52,084 | +16,573 | 2,197 | 2,247 | 156 | 242 |
| Shared | 32,850 | 49,423 | +16,573 | 2,201 | 2,250 | 157 | 242 |

Maximum states per instruction were 26 tree/guard versus 31 hint. The new
entry added only three ELF slots to express the bounded input, yet its
proof-work response to dispatch ordering differed. Equal JIT widths did
not predict equal verifier work. This compares separately compiled source
shapes under the same recorded compiler/kernel; it does not identify the
exact pruning cause. Full raw logs and disassembly remain available. Profile
weights describe frequency, not reachable-target authority; all eight
functions remain in each loaded closure. Changing the runtime input needs
no new proof after loading the bounded program.

For timing, a permuted 64-record block (57 hot-target selections, one per
other target) was repeated at larger sizes. Thus joint target/count/seed
frequencies and the base sequence stayed fixed. Four 256-record warmups
preceded every timed entry, regardless of timed length, with symmetric
copies outside timing. Each program kept its JIT addresses across lengths;
different programs still owned different copies. All 16 paired changes in
per-record hint cost and all eight changes in target-mismatch cost had
middle halves crossing zero. No consistent relative batch-size change or
invariant-cost proof follows. In contrast, 44 of 48 adjusted absolute
per-record length comparisons had negative middle halves. These are
different quantities: the common baseline cancels in hint-minus-guard
before dividing by length, but remains when subtracting adjusted absolute
costs divided by different lengths. The README gives the exact arithmetic.

All 168 negative adjusted-cycle values, 24 negative adjusted TSC values and
outliers remain; no sample/baseline multiplexing was observed. Hardware
task cycles count user/kernel work and exclude hypervisor cycles; TSC ticks
are separate. Frequency, physical affinity, host work and scheduling were
uncontrolled. There is no isolated branch/entry price, general hint policy,
Linux speed claim or WK gain. Final-field checks do not prove every store,
fault or concurrent observation.

Evidence: the prototype's 19 adjacent CSVs total 576,017 bytes. Seven
executed sources, complete KVM serial/archive, verifier/code output and
separately saved post-run inspection remain compressed under
`results/proto-bpf-dispatch-batch-size-20261010/`. This records a source-shape
and measurement fact, adding no product rule. Current requirements remain
in [AGENTS.md](../../AGENTS.md) and [design P4/P6](../design.md). Related:
[Boolean dispatch proof work](px2-bpf-boolean-dispatch-proof-work.md),
[absolute versus relative warmup cost](px2-dispatch-warmup-absolute-versus-relative.md),
[performance attribution](performance-attribution.md).
