# Dispatch linkage, rollback and instruction-boundary lessons

This 2026-10-10 continuation reviews fixed source
[`673ca9bb5a064633fcc971ad69eb85e29c80dc8d`](https://github.com/eunomia-bpf/ebpfos/commit/673ca9bb5a064633fcc971ad69eb85e29c80dc8d)
after the [preceding review](2026-10-10-lessons-linked-and-notifier-followup.md)
at `c808525f`. Ten existing short lessons now have complete problem, dated
evidence, cause, alternatives, rule location, early detection and related
lessons. Two existing records receive scoped updates. No duplicate trap file
was added. Current compiler, verification and replacement obligations were
reviewed before small host build/API failures. The index was edited through
individual manual hunks, preserving other workstreams' entries.

Raw: `results/lessons-linkage-and-rollback-review-20261010/`. Its compressed
inventory, full delta commit bodies, changed-analysis reading register, owner
patches, publication membership and check output remain untracked and retained.
The adjacent [CSV extract](2026-10-10-lessons-linkage-and-rollback-followup.csv)
contains the small audit counts; it is documentation evidence, not a compiler,
verifier or guest measurement. This workstream created no execution run, copied no
canonical IR/BTF/image, changed no product code and deleted no raw output.

## Fixed source and reading

The source inventory accounts for 7,255 parent commits from the first commit,
4,197 dated October 6 onward, 12,887 history files (3,442 Markdown), 32 idiom
files and all 45 design revisions. Expanded bytes including design snapshots
total 6,236,196,824. Inventorying those bytes is not a fresh whole-document
reading claim. Prior whole readings continue through the linked review above;
this continuation reads all 62 new full commit bodies and the changed evidence.
There are no changed design revisions or idiom files in this delta. Current
AGENTS/design were read; pending working-tree idiom/product changes were not
treated as fixed-source findings.

All 20 changed data analyses were read in full, with 158 distinct complete
paragraphs retained in the reading register; repeated paragraphs were inspected
once rather than reprinted. The changed non-data history was compared through
complete delta patches, alongside whole new WK reports and primary prototype
analyses. The owner patches include H1's kernel/relocation cross-check and M2's
saved prior graph/status. H1 retains its 940-path/1,203-parent-message register,
103-project-kernel-message cross-check, 352 detailed lessons and three topic
summaries preserving 99 unrelated mappings. H2's prior complete reading remains
unchanged. These era records retain their own bounds; LS does not claim to
have repeated their original historical source experiments.

The data analyses resolve historical headings and source scope without adding
coverage. The October 4 section comparison gains a map-only admission while
losing code generation for two source bodies; newer classifier attempts abort
without a full census. The selected-provider reload exposes `alloc_vfsmnt`'s
maps-only legacy success and distinguishes map exports from loaded programs.
Indexed-field candidates remain unapplied with an unresolved overrun control;
producer-location reports change neither target authority nor admission.
Following-read byte controls and global address-word controls keep separate
host, differential and stock-load scopes. Raw-retirement annotations do not
supply new execution. Evidence: [section comparison](data/m2-boot-features-cut-20261004.tar.gz.md),
[selected-provider audit](data/m2-u-map-export-selected891-20261004.tar.gz.md),
[deferred field effects](data/sc-indexed-field-effects-20261009.tar.gz.md),
[producer reports](data/sc-producer-sites-20261010.md),
[following-read controls](data/p-byte-following-kvm-20261009.tar.gz.md),
[address words](data/v-global-address-words-20261009.tar.gz.md).

## Completed lessons and retained limits

| Lesson | Evidence and design consequence |
| --- | --- |
| [Global record dispatch](../lessons/px2-global-record-dispatch-admits-with-more-stack.md) | Real source factoring admits bound 40 at 7,018 processed instructions instead of the inline form's work-limit stop, while increasing the caller frame 40→48 bytes. Global factoring and its verifier boundary are separate candidate causes; no timing or generic Linux gain follows. |
| [Static record dispatch](../lessons/px2-static-record-dispatch-admits-with-more-work.md) | Matching unlinked entry/dispatcher bytes and JIT sizes with different BTF linkage admit both forms, but static verification completes at 919,704 instructions versus global 7,018. Independent global contracts trade caller facts for separated verification; detailed pruning is not proved. |
| [Eleventh-group boundary](../lessons/px2-static-dispatch-hits-work-limit-at-eleventh-group.md) | Static admits bound 43 and stops at 1,000,001 at 44; global admits both. Smaller failed peak-state counts do not explain the stopped work, and the rejected static entry never executes. |
| [Double shifts](../lessons/double-shift-width-and-defined-count.md) | 624 defined native cases match, while 96 undefined count observations supply no range or required value. The i16 funnel-shift mismatch at count 16 is a documented-contract inference, not an executed LLVM replacement. |
| [Carry folding](../lessons/carry-folding-loses-arithmetic-flags.md) | All 320 paired destinations agree, yet 128 pairs differ in defined flags. Original operands/carry and instruction-specific flag effects remain necessary; no product lowering or BPF admission ran. |
| [Dependent compensation](../lessons/px1-notifier-dependent-inverses.md) | All 16 dependent native forward-undo cases retain residuals despite successful exact inverses; reverse fixture controls restore state. Compilation preserves Linux traversal rather than inventing transaction semantics. |
| [Escaped owning references](../lessons/px1-rollback-published-reference.md) | Eight saved-reference cases write the abandoned replacement after owner restoration, RCU completion and staging-reference release. Correct lifetime is not alias revocation; reloading intentionally changes selection. |
| [Frozen core membership](../lessons/frozen-core-membership-outlived-prepared-graph.md) | Saved-reader correction changes total 1,928→1,923 and measured 1,924→1,921 while compiled/admitted/closure counts stay fixed. Frozen image names and selected graph subsets must stay distinct. |
| [BTF function linkage](../lessons/px2-btf-function-linkage-is-vlen.md) | A kernel-style helper name fails the public libbpf host build; kind-specific `btf_vlen` recovers linkage. This metadata extraction neither reruns the guest nor changes acceptance. |
| [Switch break layout](../lessons/kbuild-misleading-switch-break.md) | Three Kbuild indentation errors stop the first attempt before execution; the corrected source and expected-carry metadata have separately retained results. Build return codes do not become instruction verdicts. |

Primary KVM evidence and adjacent CSVs are linked by each lesson. The native
instruction controls use diagnostic AMD/KVM Linux `b809cfaaf37b-dirty #63` and
GCC 13.3.0; outlined BPF controls use LLVM 18.1.3 and canonical stock Linux
7.1.8 #10. Neither environment is silently substituted for the other. Finite
controls are not equivalence proofs, complete switching protocols or kernel
boots. Timing includes the recorded instrumentation; no runtime speedup is
inferred from verifier work or static code size.

## Related updates and current measurement

[Partial stock cohorts](../lessons/partial-stock-cohort-scope.md) now records
the completed `110731Z` comparison: 13,896 compiled, 2,866 own-body admitted
and 2,659 closure-complete among 20,965 originals. Fourteen compilation gains
and three losses give net +11; admissions gain ten with no losses and closure
gains nine with no losses. All fourteen compilation gains remain dependency
stops. Three codegen losses at `device_create` calls were never admitted,
so they cause no admission or closure loss. Multiple compiler changes prevent
per-rule attribution. The 8,205.446583-second final multi-artifact clock and
the separate 35.10-minute completed one-plugin comparison remain distinct.
Evidence: [complete WK analysis](wk-runs/wk-20261010T110731Z.md),
[named delta/CSV](wk-runs/wk-20261010T110731Z-delta.md),
[earlier one-plugin measurement](wk-runs/wk-20261010T073245Z.md).

[BPF call ABI](../lessons/bpf-call-abi.md) retains the integer-result output
storage option and its real limits. The [frozen experiments analysis and extracts](data/v-integer-results-20261010.tar.gz.md)
record `ns_to_timespec64` and `tnum_const` stock body admissions without Linux
body execution, plus a separate bounded generic differential control and failed
earlier attempts. The [132432 selected checkpoint](wk-runs/wk-20261010T132432Z-early-integer-results.md)
confirms the two closed leaves and terminal-cache integration. Its 40.452243
seconds exclude the parent's preparation and remaining full cohort; the full
delta is pending at this source. An exclusion-only data inventory for that run
supplies no verdict; the actual WK report does. The typed-pointer-store rollout
remains held; this review supplies no new compiler binding or verifier delta.

## Publication and checks

Publication membership is separately frozen at
[`3fda24b1d2656fe11d990fd7bec83da050032146`](https://github.com/eunomia-bpf/ebpfos/commit/3fda24b1d2656fe11d990fd7bec83da050032146):
1,142 Markdown lesson files, with nine surviving omissions in the shared
index. Each omitted line was added by hand in its appropriate group. Five
targets belong to the fixed-source review above. Four are later owner
publications read only for indexing: [ADX flag masks](../lessons/adx-carry-bits-have-independent-write-masks.md),
[counter copyback](../lessons/px1-rollback-counter-copyback.md),
[global record-pointer caller work](../lessons/px2-global-record-pointer-caller-exhausts-work.md)
and [BTF void pointees](../lessons/px2-btf-void-pointee-is-type-zero.md). Their
experiments and incomplete short-file structures remain outside this source
review; indexing does not promote them to completed LS records. Subsequent
pending owner entries are preserved and excluded from publication link scope.

The retained documentation validator checks all previously completed LS lesson
structures plus this step's ten completions, dated evidence, unique index
summaries, surviving source/publication membership, local links/anchors and
historical Git targets. Removed documents are checked historically rather than
restored; missing historical raw is not claimed available. Foreign dirty
documents are checked at the named publication when appropriate. The CSV
records exact counts and raw bytes after checks finish. Gzip streams are fully
decoded for integrity. These checks ran no product test or KVM guest.

The checked set contains 688 completed structures and 1,142 publication
targets, including 1,132 surviving fixed-source lesson files. Four previously
reviewed structures are available historically rather than live, and two raw
link targets are unavailable and not claimed retained. All nine compressed
audit files pass decoding; the CSV has 35 data rows and is below 1 MB. The
publication's later incomplete prototypes are indexed, not counted as new
completed records. No generated index helper is retained.

Each verified content step stages explicit paths, commits and pushes on main.
Index/implementation changes use only owned hunks if concurrent changes are
pending. An initial GitHub pack-write rejection during the compensation batch
was followed by a successful push; it did not lose local lesson work. The
analysis and small CSV are pushed before any possible raw deletion. The raw
review remains retained and later work remains outside the fixed source.
