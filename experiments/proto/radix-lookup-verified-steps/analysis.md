# Radix lookup returning-step result

The reported run is `results/proto-radix-lookup-verified-steps-20261012-01/`.
Both separate native and stock-JIT KVM controllers return zero. Raw retains
frozen sources and relative C++ dependencies, selected/generated IR and objects,
verifier logs, stack sizes, native histories, commands and full guest output.
LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests use
existing diagnostic Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built
October 3. This is its stock verifier, not WK's current L1 context. Commands
record the actual image hash. Native execution is the compiled Linux function
in userspace inside its separate Linux guest, rather than live radix-tree users.
There is no whole-image batch, product change, cycle measurement or WK gain.

The parser's [priority CSV](../integer-parser-verified-steps/priority.csv)
ranks this root sixth, reaching 12,269 compiled callers in WK `175901`'s
recorded graph. Counts overlap and include other blockers. The existing
[radix study](../archive/native-abi/radix-retry-ranking/analysis.md) answers why height fails to
bound restarts and why partial unrolling does not admit the reader. It contains
no generic returning transformation or BPF execution. This prototype answers
that remaining compiler/execution question, without repeating its cap and
incorrect-restart variants.

An initial extraction on October 11 could not open WK `210138`'s prepared
module: it had been pruned. Raw `results/proto-radix-lookup-verified-steps-20261011-01/`
records that missing-file preparation; no object or guest runs. Raw
`results/proto-radix-lookup-verified-steps-20261011-02/` records inspection of
the earlier study's retained `unit.bc.gz`. The reported run uses that exact
small unit, selected from WK `002309` with cached compilation origin
`wk-20261010T222602Z`. Its source ABI is root, index, optional parent-output
pointer and optional slot-output pointer. It has direct source loads/stores
and no ordinary callees or assembly. Source/native inputs are the same unit,
not a mixture of functions from different WK snapshots. The paired original
and cut share the same diagnostic readers and output logging. Historical
49-instruction refusals used another entry/memory contract and cannot serve
as an isolated cost comparison with this diagnostic.

The C++ pass reuses the parser's LLVM loop/dominance cut: spill PHIs and
cross-block values, then cut both backedges. The outer header is
`.preheader3`; the inner is `.preheader`. The source root reload can therefore
run before an outer pending return; resumption retains its newly loaded value
instead of repeating that read. Phase one resumes the outer header and phase
two the inner, while phase three is complete. Twenty-three spill slots, six
adapter slots and two output cells occupy 31 words/248 bytes. The larger
1,024-byte fixture reserve is not the BTF contract; the actual function
prototype describes 248 bytes. The full 112,128-byte map also holds path and
trace storage. Source answer and output values remain full-width addresses.

The output cells are placed after the generic cut determines its spill extent.
Their addresses are derived at each use from the typed record argument, so
record-relative addresses never cross a resume as scalar spills. Both output
arguments are present in this diagnostic. The source stores still occur only
on its completion path, including a completed NULL through a valid leaf or
root slot. An out-of-range return leaves the initial outputs untouched. The
diagnostic logs each source output store in order after its actual record
store; this does not add arbitrary source write authority. Optional NULL
output arguments are covered by the prior native study, not by these BPF runs.

| Calls per entry | Loaded slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Source events |
|---:|---:|---:|---:|---:|---:|
| 1 | 324 / 1,721 | 519 / 36 | 31,360 | 32,320 | 74,488 |
| 16 | 387 / 2,006 | 567 / 42 | 1,868 | 2,828 | 74,488 |

Unsplit returns -EINVAL with `infinite loop detected at insn 57`, after 137
processed instructions and eleven states; it retains both loops. Its adapter
has 64 bytes including outputs. Failed-load translated/JIT sizes are unavailable;
CSV zeros mean missing measurements. Both accepted loads have named independent
`radix_step` success against nullable memory of extent 248. The sixteen-call
group also verifies independently as `parser_group_16`, as do the two diagnostic
helpers. The processed-instruction limit stays 1,000,000. Counts include entry,
read/write logging and group work. Step, group and entry stack sizes are zero;
the reader uses 32 bytes. Logs retain a void entry-context `UNKNOWN` size
diagnostic before ordinary entry checking; it prevents neither accepted load.

The private input contains a 16-byte root (head at +8), two groups of eleven
576-byte nodes (shift at +0, slots at +40), and two payload words. Path slots
follow each chosen index at decreasing shifts of six. All storage remains
allocated. On a selected leaf read, the fixture publishes the next private
root before marking the old leaf slot with the source's 1026 retry entry.
Groups alternate; the final replacement may retain a node path, publish a
direct payload, empty the root, or leave a NULL leaf. These synchronous
controlled writes test the source reader's restart behavior, not actual Linux
shrink/insert code, SMP ordering, RCU publication or construction invariants.

The native observation clone runs the actual source body with hooks on all
five read sites (three volatile pointer reads and two shift-byte reads) and
both output stores. It clears inherited function attributes because hooks
log events and stage writes. After that history finishes, the uninstrumented
original runs on its final stable snapshot with fresh output sentinels.
All 320 stable answers and both output pointers agree, and that final source
run leaves input bytes unchanged. The original is not run uninstrumented
through those staged histories. Both forms run in the separate native guest;
the BPF guest receives its saved oracle before execution.

There are 320 histories: depths 1/3/6/11, requested retry prefixes 0/1/16/65,
four final kinds and indices 0/1/63/64/UINT64_MAX. Misses or range exits can
finish without using a requested retry. Actual native staged publications
total 5,248; 128 histories use none. Per accepted form, ordered source events
total 74,488: 74,168 reads and 320 output stores. There are 160 completed
write pairs, always the final two source events, in parent-then-slot order.
The other histories preserve output sentinels. The largest case has 1,586
events and 65 replacements. Normalization distinguishes actual allocation
pointers (offset plus 4,096), NULL and the literal retry entry. It preserves
tag bits, output identity and exact event offset/width/kind/value. Final input
comparisons normalize only known pointer fields.

All 640 BPF completions match native answers, both outputs, exact source event
sequences, publication counts and final input fields. All eight error columns
are zero, including faults, pending output checks and completed/invalid phases.
Source reads use the diagnostic nofault helper on valid mapped inputs; typed
source reference lifetime and fault semantics remain unproved. The trace
capacity protects diagnostics rather than bounding source progress. Userspace
test-run calls drive re-entry, with an 8,192-call failure limit rather than a
truncated source answer. Totals include completion and two phase controls per
case, excluding one setup entry per accepted load. The longest one-call case
uses 728 total entries. These finite comparisons establish neither arbitrary
concurrent equivalence nor a legal compiled dispatcher or kernel boot.

The first actual build and both guests pass. Host logs retain the shared
parser driver's renamed unused-function warning; that driver is never called.
Canonical IR/BTF and images are not copied.
