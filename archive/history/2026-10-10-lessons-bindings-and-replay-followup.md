# Binding identities, shared effects and completed replay review

LS continues the [scalar/ownership review](2026-10-10-lessons-scalar-and-ownership-followup.md)
from fixed source `f4a0b12b035fd53c2241a403dcceb7e105bb4660` through
[9606dcfe6a813db2c9561a838f885ea1126b9157](https://github.com/eunomia-bpf/ebpfos/commit/9606dcfe6a813db2c9561a838f885ea1126b9157).
The [adjacent CSV](2026-10-10-lessons-bindings-and-replay-followup.csv) records
source, reading, publication and documentation-check counts. Collection and
checks remain compressed under `results/lessons-bindings-and-replay-review-20261010/`.
LS ran no compiler, stock verifier or guest, copied no canonical IR/BTF/image
and deleted no raw.

Current compiler/runtime findings came first. One distinct function-value
trap gets its own file, eight short records are completed, two measured
replay records are updated and one duplicate is consolidated. Nine index
lines are added individually by hand: the new trap and eight missing
publication entries. Five later publications are read only for indexing,
not included in fixed-source completion claims. H1 retains the earlier
unrelated-workload summaries and their 99 dated mappings; H2's October 1–6
history remains separately owned. No Markdown/index generator is used, and
the removed helper stays absent.

The new [binding function-value lesson](../lessons/static-call-function-values-retain-binding-identity.md)
separates translating address-bearing references and preserving distinct
binding identities from closing mutable target sets. The completed
[lookup lesson](../lessons/binding-lookup-interned-metadata-kind.md) retains
metadata-kind interning despite unchanged executable IR; the completed
[body-replacement lesson](../lessons/delete-body-clears-binding-metadata.md)
retains the lost contract and three successive target selections. These are
SC's original host controls, published in LS's earlier mixed staged-file
commit, not tests run by LS. Eight materialized canonical bodies and two
host-emitted BPF forwarding entries close no unresolved target set and supply
no stock admission, differential Linux result or runtime publication protocol.
[Producer analysis and CSV](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md).

The completed [carried-cursor](../lessons/px2-carried-cursor-reduces-work-with-larger-code.md)
and [packed-progress](../lessons/px2-packed-progress-loses-small-step-admission.md)
records retain opposite outcomes from removing private reads. Carrying cursor
reduces work in admitted forms while code and some state counts grow. Carrying
index in a packed return loses all smaller admissions despite smaller native
code and exact scalar values on selected verifier paths. Those paths are not
execution traces. Failed stock loads are censored and never execute; final
native/admitted-BPF agreement supplies no general volatile-history equivalence,
pointer authority, budget reset, runtime speed or WK gain. Later owner-added
byte-progress paragraphs remain preserved with their own publication scope.

The completed [cache-fault](../lessons/cache-flush-is-not-a-nonfaulting-prefetch.md)
and [shared-bit](../lessons/distinct-bit-updates-share-a-memory-word.md)
records retain full machine effects beyond final bytes or correct returned
carry. Flush faults where the measured prefetch hints do not, yet succeeds
through read-only mappings. Distinct unprefixed bit clears lose changes in
one word despite four correct carries; LOCK controls fit complete orders.
These are native AMD/KVM observations, with no compiled lowering or stock
verdict. They do not justify replacing source prefixes, granting pointer
permission, predicting cache completion or claiming other schedules/widths.
Timing windows include instrumentation and have untraced outliers.

The completed [duplicated-buffer lifetime lesson](../lessons/px1-tee-pipe-buffer-lifetime.md)
retains 96 native cases, 864 snapshots and 131,328 returned bytes, with shared
pages/methods surviving original closure and an actual grace period. The
completed [page-reference baseline lesson](../lessons/pipe-page-reference-count-includes-non-pipe-holders.md)
retains the separate host extractor's three-versus-two failure, unchanged
passing guest, corrected transitions and inferred extra-holder explanation.
The duplicate `px1-page-reference-count-is-not-queue-owner-count.md` is removed
after merging its evidence; the producer README points to the surviving file.
No references or history are discarded. The later operations-rebind paragraph
already added by its owner remains preserved, without expanding this fixed
source's primary reading or claiming safe code unloading. Native code remained
resident, and a total count is not an instrumented census of all holders.

The updated [generated-input lesson](../lessons/frozen-replay-used-live-assembly-catalog.md)
and [fresh-load lesson](../lessons/new-stock-loads-versus-changed-objects.md)
retain the completed [prior-plugin delta and CSV](wk-runs/wk-20261010T155611Z-delta.md).
Its exact baseline prepared source and inventory now match. Six own-body
gains and `tk_xtime_add`'s loss give net +5 admissions but one closure loss
and no closure gain. The complete clock is 1,520.383 seconds / 25.34 minutes,
with 13,696 reused records and 379 fresh loads; fresh loads are not a
changed-object count. The few-minute goal remains unmet, and the different
prepared baseline in the earlier 35.10-minute control prevents causal speedup
attribution. The diagnostic replay does not replace canonical 13,932/2,904/
2,696 coverage. The [current-source start](wk-runs/wk-20261010T162136Z-start.md)
records six changed artifacts and no canonical hash change, with no completed
result at the source cutoff. No entries execute and no memory-model arm runs.

## Reading scope

All 64 delta commit bodies, all 24 selected changed data analyses (224
paragraphs) and both line-bounded chunks of the era-owner/idiom patch were
read completely. Complete primary readings include SC's report/CSV and
binding helper/pass/test patch; carried/packed prototype READMEs; the cache
and shared-bit READMEs; tee README and full analysis; completed WK analysis,
delta and current-source start; and existing related lessons. The complete
156-line M2 addition was read as a patch, not a fresh reading of its unchanged
11,908-line predecessor. AGENTS, current design and implementation were read;
large index/chronology and data INDEX/RETIREMENT reports were scoped locators.
Truncated combined displays were recovered in smaller displays before counting
the selected readings complete. The initial broad data collection includes
INDEX/RETIREMENT; a separate compressed selection identifies the 24 analyses
actually read completely. Selected WK CSV metrics are scoped reads, not a
fresh manual audit of every blocker row.

The fixed-source inventory covers 7,921 parent commits from the first commit,
4,863 dated October 6 onward, 13,722 history files (3,577 Markdown), 32 idiom
files and all 45 design revisions; the delta has no design revision. Its
127 changed history/idiom paths and 6,405,353,254 expanded bytes including
design versions are membership/size counts, not a claim that every cell or
six gigabytes were freshly read by eye. Complete earlier history/design/
stopped-workstream reading remains in the predecessor chain and H1/H2 reading
reports. Historical LK and fetched-atomic/alignment recovery prose was read
without duplicating already covered source/admission/identity traps. P's
sparse caller-range attempt still refuses the unproved indexed assembly
frame access; no guessed bound or emission/admission gain follows.

Publication membership is frozen separately at
[f4c19f9e5fdd8abb7a2d7fbe6162f93c6179fb3e](https://github.com/eunomia-bpf/ebpfos/commit/f4c19f9e5fdd8abb7a2d7fbe6162f93c6179fb3e):
1,251 Markdown lesson files, 1,243 existing index lines and eight missing lines.
The later [PTE-bit](../lessons/cleared-pte-bits-do-not-reset-cached-translation.md),
[PTE print-type](../lessons/pte-value-print-format-type.md),
[duplicated-method rebind](../lessons/px1-tee-operations-rebind.md),
[byte-progress](../lessons/px2-byte-progress-does-not-restore-admission.md)
and [caller-index](../lessons/px2-caller-index-preserves-cursor-return-admission.md)
lesson bodies were read completely only to add their missing index entries.
Their producing workstreams retain prototype/execution/data responsibility. Later
drafts/publications remain outside this fixed-source completion scope.

All commits restrict explicit paths and use checked subprocess results.
Shared index edits change individual lines and preserve concurrent entries;
selected shared-file diffs are inspected before commit. This review does not
repeat the prior plain-commit control-flow mistake or validate foreign product
changes. Checks cover detailed structures, unique index entries with summaries,
all surviving frozen publication targets, local links/anchors and cited Git
objects. Checks pass for 781 detailed structures and all 1,251 frozen
publication targets, including 1,246 surviving source-cut lesson files. The
one consolidated source file remains available in Git. Four removed
historical structures and one unavailable document target are checked at
retained versions; two historical raw links are not asserted available.
All twelve retained gzip files decode, and the 36-row CSV is 1,340 bytes.
Historical unavailable paths are checked at retained Git versions;
raw historical links imply no current availability. Dirty foreign prose is
checked at its committed publication version. Exact counts/availability are
retained in the CSV and compressed checks. Retained raw gzip files must decode;
the adjacent CSV uses LF and is below 1 MB. These are documentation checks,
with no new product rule, verifier change or execution claim.

The first CSV extraction passed the documentation validator, then stopped at
a temporary summary-path suffix retained from the preceding review. The
compressed failure note records that host orchestration error. Correcting
the path allowed extraction; no failed invocation is treated as completed,
and it supplies no compiler/guest failure or Markdown-generation claim.
