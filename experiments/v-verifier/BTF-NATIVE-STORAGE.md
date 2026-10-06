# Native aggregate storage types, 2026-10-06

Source commit `7203249b` extends the C++ LLVM/libbpf pass to recover native
aggregate storage roots and pointer-field types through folded LLVM address
expressions. The stock checker and budgets are unchanged. Fresh original loads
remain **784 compiled / 9 accepted**; the frozen matching replay remains
**747 compiled / 20 accepted / 17 clean composed**. **V gain 0.** The remaining
type-class failures require further work.

## Generic compiler rule

A native `.ksyms` declaration can describe an array or record rather than a
function-register ABI value. The pass now checks its unique matching native
BTF VAR against the actual LLVM allocated storage: every physical field,
offset, size and array bound must match. Explicit LLVM byte padding may occupy
only gaps between native fields. A union representation must be one full-sized
native alternative; ambiguous pointer-member loads remain untyped.

Available source descriptions must match the same native VAR, including their
fields and qualifiers. Missing debug descriptions, nonempty debug expressions,
unsupported tags, incompatible storage and ambiguous VARs are skipped. Nested
source forward declarations do not prevent recovery when the available graph
and actual storage match. The pass adds no trust, authority or parent extent.

LLVM constant-expression GEPs, full pointer-width casts and constant add/subtract
now propagate the same type/offset facts as instruction addresses. Field loads
still need an exact matching native field within the record or array. Truncation,
unknown scalar roots, variable address expressions and ambiguous union loads
receive no pointer-field fact. No source operations, memory accesses or emitted
objects are rewritten.

The pass reports `global_storage_roots` alongside existing pointer, field and
container facts. This is analysis for later LLVM consumers; descriptive BTF
alone does not change the stock verifier's register provenance.

## Validation and actual source diagnosis

Nine emitted-BTF/LLVM regression cases pass with the product plugin and both
frozen cohort plugins: precise and forward source graphs, integer constant
expressions, missing descriptions, nonempty expressions, wrong source layout,
wrong LLVM layout, wrong array bounds and duplicate native VARs. Positive cases
recover two roots; negative and ambiguous cases recover only eligible roots.
Executable fixture sections and emitted BTF bytes match the unmodified inputs,
repeat recovery is idempotent, and native BTF is unchanged. Existing type,
global, registered-import, source-record, kfunc-marker and import checks pass.
These host checks are diagnostics, not execution evidence.

Actual captured `ktime_get` IR declares `timekeeper_data` as a one-element
640-byte `tk_data` array. Its LLVM representation includes explicit padding
and merged identified records; its available source graph matches native BTF.
The new rule recovers two storage roots, sixteen field accesses and four
pointer values. A read-only C++ comparison of the captured control and candidate
finds identical LLVM operations after removing debug/type descriptions and
normalizing the module name. The captured diagnostic input predates the last
import-scope rule; it is not a full-cohort control replay.

## Measurement identities and interrupted-run recovery

The original source remains the pinned 1,031-function
`/workspaces/canonical/20261004-f696333e3/` cohort. The matching comparison
uses the frozen 1,009-root c775 source and matching generated-authority image,
not a later canonical repin. All 1,031 original and 998 available matching
source-unit hashes were checked against recorded inputs.

The matching producer freezes R's C++ recipe
`e89cec600f66895a3973398c1872b7b0ce537cba`, loop scopes `f1c022ab` and import
scopes `7be0c44c`, adding this storage rule. The original recipe also retains
its previously measured pointer-global rule. Later shared compiler changes
are excluded from both comparisons. Python only orchestrates commands and
reads reports; no removed Python generator is restored, copied or called.

Two external container restarts interrupted compilation at 419/309, then
498/420 matching/original report rows. The archived reports were recovered,
their completed rows preserved and only the remaining source roots rebuilt with the same
plugins, inputs and images. Joined reports cover each root once. Consumed
original source copies and large completed logs are removed or compressed as
compilation progresses. Counts below come from the completed joined builds
and fresh KVM loads.

Actual LLVM 18.1.3 / Linux 7.1.8, stock checker and existing budgets,
cc0b static libbpf, four-vCPU q35 KVM with 2 GiB guest memory. Recorded
orchestration from `97dbdc09` runs under `flock /workspaces/.agent-state/locks/kvm.lock`; only one
guest runs at a time. This lane uses four compiler workers total and runs no
kernel build or LTO link. Matching image SHA-256:
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
Original image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.

## Full cohort measurements

Both complete compiler stage counts match the recorded baseline. Matching:
747 built, 178 codegen, 71 entry, 11 extraction and two lowering failures.
Original: 784 built, 205 codegen, 40 entry and two lowering failures.
Sixty-one matching and 44 original compiler reasons differ, including node
addresses and selected first codegen errors; both sides are retained in the
[complete 2,040-root table](btf-native-storage-20261005.tsv).

Stock KVM admits **20 matching**, classes **71/46/610**, and **9 original**,
classes **24/17/734**. Every verdict and raw load diagnostic matches its
recorded baseline; there are no admission gains or losses. Original loads
use ordinary FENTRY and install no bindings. No original composed execution
is claimed.

Across paired LLVM pass reports, storage analysis changes descriptions in
379 matching root IDs and 65 original root IDs:

| Cohort | Paired reports | Added storage roots | Added field facts | Added pointer facts | Added integer-pointer facts |
|---|---:|---:|---:|---:|---:|
| Matching | 1,921 | 1,021 | 1,001 | 172 | 28 |
| Original | 2,018 | 76 | 0 | 0 | 0 |

These are occurrences across stages and closures, not additional functions
accepted or executed. Import, call-parameter and container counters do not
change. The original reports gain root descriptions while their field and
pointer totals remain unchanged.

Whole ELF objects differ in 673/747 matching pairs and 5/784 original pairs.
Executable sections match in 743/747 and 779/784 respectively. The matching
four differences are `complete_walk` and three serial8250 functions, already
observed to vary in prior old-rule replays. The original five are the same
four plus `serial8250_start_tx`. No full executable-byte identity or typing
improvement is claimed from these layout differences; actual objects and
byte-comparison reports are retained. The storage rule itself changes only
type descriptions, and the captured `ktime_get` operation comparison and
fixture byte comparisons are the narrower semantic checks performed here.

Real combined matching KVM loads and binds **20**, exercises **18** and runs
**17** without fallback, with **1,822 compiled calls / 17 fallbacks**.
All fallbacks are in `sigaction_compat_abi`; `kernfs_active` and
`tracefs_d_revalidate` are not exercised. BusyBox output equals native,
the workload succeeds and QEMU exits zero. **V composed gain 0.** Existing
optional BTF-load warnings, including `special_mapping_close`, remain in the
raw accepted-program logs; this step does not claim that every emitted BTF
graph is accepted.

Both emitted-form audits are clean: matching **747 objects / 2,213 functions**,
original **784 / 2,893**, with an exit in every published entry. Each contains
80 actual KOperation metadata sidecars. The matching private fatal-bug call
is terminal under the runtime's actual `KF_NORETURN` registration. Earlier
repairs of the 30 targeted indirect-call, reserved-register and missing-exit
forms remain at their LLVM IR origins; no emitted-object rewrite is performed.

## Remaining type cluster and evidence

The matching class (a) cluster remains 46 typed-offset accesses, 18 scalar
dereferences and seven unknown effect pointers. Recovering a native array's
layout and pointer-field type does not turn the stock verifier's generic
memory-span root into a typed kernel pointer. Variable-index bounds, stored
pointer provenance, whole-record padding accesses and parent extents remain
separate constraints. This rule supplies descriptions for LLVM consumers;
it inserts no arbitrary scalar cast, helper read, memory rewrite or extent
reset. The checker and verifier limits remain unchanged.

Raw evidence: `results/v-btf-native-storage-20261005.tar.gz`, with actual
objects, frozen C++ sources/plugins, stock/composed KVM transcripts, type and
byte comparisons, and raw compiler reasons. The cited
`cited-ir/ktime-control.bc` and `ktime-candidate.bc` retain the actual captured
IR diagnosis and its candidate. Full cohort IR and images stay outside
results. Completed logs are compressed; owned build output and expanded raw
results are removed only after all archived file hashes and gzip integrity
are checked.

Archive SHA-256:
`ffd7fe66596de4cfe99d3e8fd516ced4f8c02d4e790950eabc804bdfcc2acc9e`.
All 63,251 regular/hardlinked files match their recorded hashes; gzip integrity
passes. The archive is 372,187,462 bytes. Expanded evidence and
`.build/v-btf-native-storage` have been removed; other lanes' files are
untouched.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
matching c775 747 compiled / 20 accepted, classes 71/46/610;
17 clean composed functions, V gain 0 this step.**
