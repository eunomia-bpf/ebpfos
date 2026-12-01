# Pointer contracts, literal storage and preserved instruction state

This 2026-10-10 continuation reviews fixed source
[`7399801f73de09f585629462d0f3e03dcbfbfd6b`](https://github.com/eunomia-bpf/ebpfos/commit/7399801f73de09f585629462d0f3e03dcbfbfd6b)
after the [preceding review](2026-10-10-lessons-linkage-and-rollback-followup.md)
at `673ca9bb`. Seven distinct traps receive new files, seven existing short
records receive the complete lesson structure, and three related lessons receive
scoped updates. Compiler, verifier and replacement obligations came first;
small host API failures followed. Individual index lines were edited by hand.

Raw: `results/lessons-pointer-and-carry-review-20261010/`. Compressed inventory,
full delta commit bodies, changed-analysis reading scope, era-owner patches,
publication membership and check output remain untracked and retained. The
adjacent [CSV extract](2026-10-10-lessons-pointer-and-carry-followup.csv) records
small audit counts. This is a documentation review: it ran no compiler or KVM
guest, copied no canonical IR/BTF/image, changed no product code and deleted
no raw. The compiler and guest measurements below cite their owners' evidence.

## Fixed source and reading

The inventory accounts for 7,305 parent commits from the first commit, 4,247
dated October 6 onward, 12,933 history files (3,455 Markdown), 32 idiom files
and all 45 design revisions. Expanded bytes including design snapshots total
6,242,571,506. Inventorying these bytes is not a fresh whole-document reading.
The preceding review chain retains the original full-history readings. This
continuation reads all 50 new complete commit bodies, all 16 changed data
analyses (112 distinct complete paragraphs), and the complete changed era-owner
patches. There is no design revision in this delta. Current AGENTS/design,
the changed integer-result idiom paragraph and relevant implementation/index
sections were read; this does not claim a fresh whole-index reading.

Whole primary readings include the record-pointer, ADX and INC/DEC reports,
nested-drain and counter-copyback analyses, integer-result report, producer-site
report, selected leaf checkpoint and queued replay request. The linked-literal
report's new comparison and its complete compiler/test patch were read; the
long report is not claimed as a new whole reading. Broad clipped displays were
resumed in smaller chunks. Retained reading scope distinguishes complete
analyses from scoped source patches.

The owner patches preserve H1's early KOperation/optional-build cross-check:
358 detailed problems plus three summaries retaining the 99 unrelated-workload
mappings. Its five new safety/interface records and extended optional-build
lesson were read for coordination, without repeating its historical kernel
experiments. H2's source-crash, MC-probe and feature-cut records retain their
own October 1–6 evidence and bounds. Evidence: [H1 collection](before-2026-10-problems.md),
[H1 reading register](before-2026-10-reading.csv), [unrelated mapping](before-2026-10-consolidation.csv),
[H2 collection](2026-10-01-to-06-problems.md).

Changed data analyses preserve source-versus-guest limits. The feature-cut
comparison separates an earlier native/legacy diagnostic from source lifting;
report and source crashes do not become execution. Producer rows remain
pre-mutation observations. Copyback's final counts and earlier return values
remain different properties; descendant permission and complete drain remain
different obligations. Repeated retirement annotations add no guest coverage.
The complete paragraphs and document identities remain in the compressed
reading register beside this review's raw inventory.

## Compiler and verifier lessons

| Lesson | Evidence and design consequence |
| --- | --- |
| [A rodata name is not immutability](../lessons/elf-rodata-name-is-not-immutability.md) | The linked section's write flag, rather than its name, withheld a writable original rodata table; the 120-site binding inventory and existing overlay stayed unchanged. |
| [NOBITS has no file-backed literal](../lessons/elf-nobits-is-not-file-backed-literal.md) | The old host reader accepted a load from a section without file bytes; the repaired negative control refuses it rather than inventing initialization. |
| [A store needs writable storage](../lessons/mc-literal-store-needs-writable-binding.md) | A literal-address load rule had also accepted a store; the MC instruction's write effect now excludes that read-only substitution. |
| [The complete access must fit](../lessons/mc-literal-needs-complete-access-span.md) | An eight-byte load beginning four bytes into an eight-byte section passed the old address-only check; width-aware bounds distinguish it from a permitted zero-byte address formation. |
| [Dispatcher publication order](../lessons/dispatcher-publication-order-used-host-addresses.md) | Report allocations changed two entries ordered by Function pointers; name ordering restores report-on/off byte equality in three checked units. The allocator explanation is inferred, not an allocation trace. |
| [Metadata operand replacement](../lessons/llvm-metadata-operands-are-not-mutable-range.md) | LLVM's const operand range rejected direct assignment; the supported replacement API repairs the host build without discarding type facts. |
| [Global pointer caller work](../lessons/px2-global-record-pointer-caller-exhausts-work.md) | The global bound-40 caller stops at 1,000,001 processed instructions before independent callee checking; static completes at 889,951. Callee nullability is a separate, then-unreached question. |
| [BTF void pointees](../lessons/px2-btf-void-pointee-is-type-zero.md) | Reader return 6 becomes 0 after recognizing type zero before concrete resolution; all twelve function rows are extracted without changing KVM verdicts. |
| [Debug tuple copying](../lessons/llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy) | LLVM 18 rejects the guessed SmallVector constructor; iterator copying retains existing parameter facts and permits the generated output argument. |

The four literal rules share the actual
[linked-constant report](../../experiments/p-asm-files/BATCH.md),
[CSV](../../experiments/p-asm-files/constant-sections-20261010.csv)
and [b26af530 patch](https://github.com/eunomia-bpf/ebpfos/commit/b26af530).
The repaired read-only control has 1,024 native/BPF matches and a 117-instruction
stock load; invalid host-negative fixtures were not executed. These repairs
credit no new whole-image bindings or admissions. [Producer-site evidence](../archive/experiments/sc-static-calls/PRODUCER-SITES-20261010.md)
separates reporting order from the unchanged target inventory.

The [integer-result ABI report and CSV](../../experiments/v-verifier/INTEGER-RESULT-ABI-20261010.md)
admit the actual `ns_to_timespec64` and `tnum_const` bodies without executing
them. A separate generic six-word KVM control performs 4,096 comparisons.
Source record layout, physical storage, argument facts and private output
temporary initialization remain obligations; pointer/float payloads, escaping
or exceptional calls and incompatible layouts remain excluded. This does not
grant authority over a kernel object. The related
[field-publication](../lessons/field-binding-write-site-publication.md) and
[section-classification](../lessons/nontext-sections.md) records now link the
separate traps instead of keeping multi-problem appendices.

## Instruction state and replacement lessons

| Lesson | Evidence and design consequence |
| --- | --- |
| [Independent ADX carries](../lessons/adx-carry-bits-have-independent-write-masks.md) | Native ADCX/ADOX controls retain separate CF/OF and preserve other flags; OF differs from signed-overflow inference in 144 measured calls. |
| [Preserved carry reaches the next instruction](../lessons/inc-dec-preserved-carry-reaches-next-instruction.md) | All 256 paired counters agree, but 128 changed carry bits produce exactly 128 changed real ADC receiver results. Value equality alone does not justify replacement. |
| [Nested drain admission](../lessons/px1-drain-nested-admission.md) | Closing all descendants stalls sixteen direct/delegated cases; task-only permission clears direct nesting but misses eight delegated dependencies. Explicit fixture permission progresses in sixteen controls. |
| [Counter copyback](../lessons/px1-rollback-counter-copyback.md) | Discard, absolute copy and snapshot-delta policies lose completed updates; a known-base atomic delta gives correct final counts in all 24 controls. |
| [Final count versus caller history](../lessons/px1-rollback-final-count-versus-call-history.md) | Sixteen atomic-delta cases retain incorrect earlier returns despite correct final totals; eight snapshot-delta cases also have correct totals with incorrect returns. |

These are native KVM controls, with separate
[ADX](../../experiments/proto/archive/native-abi/adx-independent-carry-flags/analysis.md),
[INC/DEC](../../experiments/proto/archive/native-abi/inc-dec-carry-consumer/analysis.md),
[nested-drain](../../experiments/proto/archive/runtime/drain-nested-admission/analysis.md) and
[copyback](../../experiments/proto/archive/runtime/rollback-counter-copyback/analysis.md) analyses
and adjacent CSVs. They execute no compiled replacement and measure no stock
BPF implementation. Native timing includes instrumentation. Both instruction
controls retain a watchdog notice with untraced cause; no compiler fact is
inferred from that notice. Drain stalls are finite observed windows followed
by diagnostic rescue, not unbounded-hang proofs. Fixture-held lifetimes and
eventual reference release establish neither general propagation nor safe
code retirement. [Design](../../docs/design.md) owns source fidelity and the stronger
compiled switching obligations.

## Measurement and publication

The [selected 28-leaf stock checkpoint and CSV](wk-runs/wk-20261010T132432Z-early-leaf-gains.md)
admit all 28 selected original source-graph leaves, with two exact reused
verdicts and 26 fresh stock loads. Selection excludes 415 other leaves without
completed compilation. Its 23.358236-second recipe and separate 0.240620-second
saved-triplet audit are not full-image or one-rule clocks. The
[queued changed-plugin replay](wk-runs/wk-20261010T132432Z-incremental-replay-request.md)
has no execution result at this source. The updated
[checkpoint lesson](../lessons/partial-stock-cohort-scope.md) retains that
distinction and the previous completed 35.10-minute comparison. Source plans
cannot fill a pending measurement. [Typed-pointer-store rollout](../lessons/typed-store-read-facts.md) remains held
after the admitted nullable-destination counterexample; no execution, compiler
rule, kernel pin or WK gain is credited by this review.

Index membership freezes separately at publication
[`e5131f3cba2501c00a830e1028c0e03a49b551ab`](https://github.com/eunomia-bpf/ebpfos/commit/e5131f3cba2501c00a830e1028c0e03a49b551ab).
Seven missing summary lines are restored by hand. Two are completed above;
five later owner publications are read only for indexing:
[multiply high halves](../lessons/multiply-high-half-and-signed-overflow.md),
[cross-component drains](../lessons/px1-drain-cross-component.md),
[nonnull global reads](../lessons/px2-global-record-pointer-needs-nonnull-contract.md),
[nonnull caller work](../lessons/px2-nonnull-contract-does-not-reduce-caller-work.md)
and [specialized static prototypes](../lessons/px2-static-record-specialization-retains-pointer-btf.md).
Their new experiments and short-file structures remain outside this source
review. Later pending owner entries are preserved and excluded from the named
publication's link scope.

The retained documentation checks cover completed structures, dated evidence,
index summaries/uniqueness/surviving membership, local links/anchors and
historical Git targets. Removed paths are checked historically; absent raw is
not claimed available. Foreign dirty lesson documents are checked at publication.
The adjacent CSV records exact check counts and compressed bytes. Each raw
gzip is decoded for integrity. No index regeneration helper is retained.

The checked set contains 702 complete structures and 1,161 publication targets,
including 1,144 surviving fixed-source lesson files. Four reviewed structures
are checked at historical versions rather than live; two absent historical raw
links are not claimed retained. All eight compressed audit files decode, and
the CSV contains 35 data rows below 1 MB. Later prototypes are indexed without
being counted as completed LS structures. These are documentation checks only.

Content batches use explicit paths and commit/push on main; shared documents
use owned hunks when another workstream has pending edits. An initial GitHub pack-write
failure during the literal batch was followed by a successful push. Analysis
and CSV are pushed before any possible raw deletion; all review raw is retained.
