# Preserve independently lowered reader interfaces

**Scheduler linked count stays237/827**: core91/331, fair27/87, rt5/42,
deadline17/76. [All23 files](files.csv), [all827 originals](functions.csv).
No file is complete. The807 compiled count is reused from WK.

After the preceding42-entry argument audit and24-function provider intake,
this step checks the next11 native-entry ABI refusals and3 historical
private-helper ABI roots, in scheduler file order. Fresh preparation finds
**two** roots currently reaching the reader mismatch. The third historical
root, `pull_dl_task`, refuses an earlier source import with the refreshed
provider pool; it is not credited as repaired by this rule.
[All14 callers](arrivals.csv), [actual dependency edges](preparation-causes.csv).

The compiler defect is an ODR symbol collision. A reader lowered with five
physical arguments and another compacted to one keep the same symbol name.
Opaque-pointer LLVM linking merges them; LLVM verification accepts calls whose
physical argument lists differ from the selected definition. The existing
compiled-call audit correctly rejects them. Native source type equality cannot
repair that machine interface.

`compiled-imports --link` now performs the existing checked import followed by
LLVM's ordinary only-needed join. Before joining, compiler-generated ODR readers
with the existing `ebpfos.checked.read` attribute, no escaped address and a
distinct debug definition receive input-local symbols. Their actual bodies,
LLVM/BTF linkage, source parameters and annotations remain intact; they are
neither made static nor inlined to obtain admission. Unmarked/strong functions
retain ordinary linking and the existing ABI audit. The component runner uses
this combined C++ join; declaration-only mode remains available. Python changes
only invoke the compiler tool. No native binding, memory contract, kernel or
verifier rule changes.

Both current reader-ABI roots advance, removing five mismatched call edges;
fresh emissions increase **0→1**. `migration_cpu_stop` now emits, while
`enqueue_dl_entity` retains missing `task_contending`/`cpudl_set` bodies and
an unestablished checked dispatch set. [Class counts](classes.csv).
All11 native-entry ABI refusals remain: four missing source/native entries,
three logical argument layouts, two register-ABI lowerings, one used pointer
turned scalar and one physical result mismatch. [Exact ABI records](entry-abi.csv).
P/RT own original entry/register interfaces; P/V own layouts and source values.
No used pointer or missing return value is erased or fabricated.

Two KVM arms offer279 prior bindings plus the newly emitted caller. Both
preserve and restore all279, with zero cold/controller errors and duplicate
observations; all **4194 entry-byte observations match**. The ordinary workload
succeeds and the injected-failure workload fails as expected while restoration
completes. The new caller rejects at instruction31: a scalar CPU-derived address
is passed to `_raw_spin_lock`, **R1 type=scalar expected=fp**, after30 processed
instructions. U/V own the missing pointer representation; the helper symbol
repair supplies no such capability. No newly emitted caller links in this step.
[KVM arms](arms.csv), [entry observations](entry-bytes.csv).

The final compiler excludes escaped reader addresses. Rebuilding and preparing
all14 again preserves every status and produces the exact guest object/table,
so those KVM receipts apply to the final emitted bytes; no second execution is
claimed. [Comparison](final-comparison.csv). The guest compiler's earlier source
is reconstructed in the archive by removing only that later exclusion, marked
as reconstructed. Initial/final binaries and build commands remain retained.

Ten join controls pass, including8194 host return/store pairs over ordinary and
volatile reads. Two volatile loads remain, and mismatched existing calls still
fail the unchanged audit. The initial strong-symbol control wrongly expected
LLVM's only-needed link itself to reject; LLVM reused a definition and left the
mismatch for the ABI audit. The corrected expectation and original diagnostic
are retained. Existing12 C-import,17 constant-parameter and24 packet controls
also pass: **63 controls,17673 host pairs** total. [Controls](controls.csv),
[counts](control-counts.csv), [diagnostics](diagnostics.csv).

Raw evidence: `results/sch-private-readers-20261016-03/`, including both compiler
recipes, all14 inputs, closure/native-ABI reports, controls and
`kvm/{compiled,failure}` verifier/link/rollback logs. The unchanged execution
image is `results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8
build6, LLVM18.1.3/BPFv4,7369 registered original IDs, vmlinux SHA256
`20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
Its historical2048 subprogram cap is not pristine stock256. SC's newer8459-ID
handoff is a separate image awaiting coherent linking interfaces; none of its
registrations is credited here. No whole-image batch or timing study runs.
Individual hits, Linux return/state equivalence and per-call cost remain
unmeasured; there are zero new timing samples.

Compiler/source/header, input/intermediate and frozen-runtime archives pass
readback. [Archives](archives.csv). The source producer remains separately at
`results/sch-native-link-20261016-01/source-producer-vmlinux.gz`. The stable
`current-functions.json.gz` preserves all279 verified-entry triples; the
separate40 compiled-only providers are unchanged and remain unverified support.
After feature commit `2a977186c` was pushed, all three archives passed a
second full readback and the owned build was removed. All957 stable artifact
paths remain:837 for279 verified entries and120 for40 unverified providers.
Zero SCH build trees remain. Borrowed and raw evidence remain.
[Retirement](retirement.csv).
