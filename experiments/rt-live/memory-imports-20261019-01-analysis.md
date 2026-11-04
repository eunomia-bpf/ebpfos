# Compiled mmap file handling in two concurrent memory-policy versions

The shared source pipeline now grows an already-admitted caller with a newly
admitted original provider, then checks the complete graph again. Both live mmap
versions now contain **compiled original `ksys_mmap_pgoff`**, including file
lookup, mapping validation and reference release. They call the lower native
`vm_mmap_pgoff` through its registered, prototype-checked boundary. Two co-running
process groups execute these expanded graphs at the existing mmap/munmap syscall
entries. **Real exports 2; newly linked names 0; additional compiled callee bodies
1; per-call cost unmeasured. Full PoCs5/6 remain unaccepted.**

Raw: `results/rt-memory-imports-20261019-01/`. All source/image/load/link/run
commands use `tools/rt.py`; this is a four-original memory cut and a two-export
component, not a whole-image eBPF batch. The added script only reads evidence.
Seventeen real KVM boots comprise seven source checks, two initial workload
boots whose joined body was discarded by lowering, and eight accepted workload
boots on the corrected expanded graphs. Both initial boots remain recorded and
receive no compiled-helper credit. [Boot census](../../archive/experiments/rt-live/memory-imports-20261019-01-data/boots.csv).

| Probe-free repetition | Mixed median | Fastest tested uniform median | Reduction | Paired95% interval, mixed/uniform | Mixed wins |
|---|---:|---:|---:|---:|---:|
|1|39.590ms|42.383ms, original|6.590%|0.9162–0.9454|30/32|
|2|39.578ms|42.665ms, original|7.236%|0.9090–0.9657|27/32|

The unchanged packaged SQLite3.45.1 CLI performs fresh-connection scans versus
indexed lookups against the same immutable67,268,608-byte database. All five
assignments remain: native, uniform original, uniform eager, scan-eager/lookup-
original, and reverse placement. CPU1/2 assignments alternate across32 rotating
blocks. All six mixed/native/original/eager paired intervals are below parity.
The worst mixed/original window is **11.54x** in repetition1 and6.72x in2;
worst mixed/native is11.40x/6.66x. The mixed version also loses individual eager
windows, up to2.40x/1.43x. No tail trimming or no-loss claim.
[Every comparison](../../archive/experiments/rt-live/memory-imports-20261019-01-data/price/comparisons.csv),
[all windows](../../archive/experiments/rt-live/memory-imports-20261019-01-data/price/pairs.csv),
[application distributions](../../archive/experiments/rt-live/memory-imports-20261019-01-data/price/application-distributions.csv).

The price includes application process/loader/CLI work, validation, query work,
waiting and result export. Compilation/loading/selection and hashing remain
outside these windows. Native Linux runs separately in each paired experiment.
The six read-only boots pass1,300 CLI batches,70,200 query results,192 compatibility
checks,108 VMA/unmap checks,192 failed-open/retry checks and12 stdout/hash
comparisons. All650 job pairs overlap. Separate unpriced observation records
**1,204 compiled entries**, including1,136 calls in CLI descendants; every selected
export is observed in both groups and versions. These are application prices,
not per-call costs. The new image and expanded code differ from the previous
4.51%/5.40% result, so their difference is not an isolated speedup attribution.
[Acceptance](../../archive/experiments/rt-live/memory-imports-20261019-01-data/price/acceptance.csv).

A separate writable pair uses the existing contended SQLite workload and its
8,409,088-byte shared inode. Both guests pass254 worker checks,60 VMA/unmap
checks,8 lock checks and8 hot-journal checks. They commit9 transactions, abort8
and kill one spilled writer per guest; the survivor recovers the real journal.
The expanded compiled guest records **302 entry calls:194 mmap/108 munmap**,
including131 calls in three actual CLI processes. Its22 owner rollbacks include
12 resource inverses,24 mapping/12 descriptor reversals, two real ENOMEM partial
inverse refusals and retries, two failed restoration transports and recoveries,
and two ownership transfers on commit. Final code rollback restores native.
All actual CLI outputs match the separate native guest.
[Checks](../../archive/experiments/rt-live/memory-imports-20261019-01-data/checks.csv),
[actual entries](../../archive/experiments/rt-live/memory-imports-20261019-01-data/entry-attribution.csv),
[inverse graph](../../archive/experiments/rt-live/memory-imports-20261019-01-data/inverse.csv),
[compatibility limits](../../archive/experiments/rt-live/memory-imports-20261019-01-data/compatibility.csv).

## Two generic framework repairs

First, native-import discovery previously combined catalogued ELF imports with
libbpf's first unresolved extern. On the exact two old helper objects it reported
seven imports and hid two uncatalogued later trace functions. It now intersects
all undefined object names with actual native-image code symbols as well as the
catalogue. The same objects report **7→9 imports**. All four uncatalogued functions
remain `missing_checked_declaration`; data does not become callable, and discovery
creates no contract. Three imports are selectable and two projected providers
are absent from the old image. [Matched discovery](../../archive/experiments/rt-live/memory-imports-20261019-01-data/native-imports.csv).

The scoped native catalogue supplies all nine actual dependencies through the
existing original-source ABI exporter. Eleven original interfaces (these nine
plus the existing two boundaries) are retained across seven original translation
units; the existing generic scalar-packet mechanism adapts three wide calls.
The image has31 registrations, not a private verifier or new KOperation. `fget`
uses KF_ACQUIRE|KF_RET_NULL and `fput` uses KF_RELEASE. The nullable `file` argument
of original `vm_mmap_pgoff` remains nullable for anonymous mappings. Original
native function bodies/prototypes stay intact. The balanced file-reference
control admits in KVM; the two leaked-reference variants reject for ownership.
Double release rejects the invalidated pointer at the second `fput` with the raw
`btf_prototype` diagnostic. No negative control executes.
[Interfaces](../../archive/experiments/rt-live/memory-imports-20261019-01-data/native-interfaces.csv),
[actual load verdicts](../../archive/experiments/rt-live/memory-imports-20261019-01-data/source-outcomes.csv).

Second, the source linker used to skip all already-admitted callers. It now
retries callers that can gain an admitted provider, with dependency-first source
joins and a fresh complete verification. An unsuccessful compile/load keeps the
previous admitted graph and retains the attempted graph separately. The first
attempt exposed another real bug: the join metadata named `ksys_mmap_pgoff`, but
the subsequent per-root native selector replaced its definition with a native
call again. The generic boundary selector now excludes all joined component
bodies, including their packet mappings and contracts, separately for each unit.
An old compiler recipe lacking this capability refuses instead of silently
claiming the joined graph. Retry clears the prior unit's exclusions; parallel
versions retain separate selections. Unrelated native contracts are unchanged.

The emitted objects establish the result independently of that metadata:
original/eager BPF instruction counts grow28/33→96/100; both define the compiled
helper and import only `fget`, `fput` and the checked lower VM packet. Neither
imports the former native `ksys_mmap_pgoff` packet. These counts include load and
read support and are **not** a timing or native-machine-instruction comparison.
The complete graphs admit before entry preparation and again through current-
image runtime loading. Forty-nine focused host controls pass, including failed
caller-growth preservation, parallel packet-provider selection, old-recipe refusal
and the actual uncatalogued-import ELF case.
[Object witnesses](../../archive/experiments/rt-live/memory-imports-20261019-01-data/body-artifacts.csv),
[subprogram verdicts](../../archive/experiments/rt-live/memory-imports-20261019-01-data/subprograms.csv),
[host controls](../../archive/experiments/rt-live/memory-imports-20261019-01-data/host-controls.csv).

The CLI report reader also stops requiring a historical pre-fix host experiment
for every later failed-open/retry KVM application. Every current refusal and
retry remains checked. Historical reports with that fixture retain their old
extract exactly; its absence does not fabricate a pre-fix result.

## Remaining obligations and identity

Original `__vm_munmap` now compiles and reaches actual verifier instruction
analysis; its own-body load refuses `R1 must be referenced or trusted`.
Its larger source graph stops earlier at unresolved callbacks in `__split_vma`
and `remove_vma`. These are distinct cuts, not a regressed admission. Standalone
`ksys_mmap_pgoff` entry preparation still refuses `native_register_limit`.
Its body executes inside linked syscall callers; it is not linked at its own
entry and earns no missing-native-entry or own-entry headline credit.
[Entry outcomes](../../archive/experiments/rt-live/memory-imports-20261019-01-data/entry-outcomes.csv).

The committed51232297b snapshot has3,688 distinct linked names; this step adds0.
The earlier af1010181 snapshot had3,686. Neither total includes this helper as a
new own-entry link. No whole-image throughput claim follows from this scoped
step. The remaining native VM writer, syscall-table task routing, C bootstrap
resource journal and SQLite shared-write undo keep full PoCs5/6 unaccepted.
The two policy algorithms differ in population work; they are not two independently
compiled mutable VM implementations. Current representation, locks, lifetime,
callbacks, in-flight work, migration and rollback bounds remain explicit in
[compatibility](../../archive/experiments/rt-live/memory-imports-20261019-01-data/resource-compatibility.csv).

The image is pinned kernel28f4a530b0 with FILE_LOCKING=y, SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
The compiler is LLVM18.1.3 with the previously disclosed2,048-subprogram cap
(upstream256) unchanged. The frozen SDK retains the earlier borrowed tools,
with the two plugins rebuilt at af1010181 in the preceding step. The control
plane starts from source snapshotac2cda965 with this step's explicit overlays;
`source-versions.zip` retains initial, actual corrected-run and final host-checked
source forms, including the older and extended borrowed native recipe. The final
host-only retry-clear change does not change the compiled graphs exercised here.
Full commands, intermediate objects, BTF, configurations and raw failure logs
are retained. [Inputs](../../archive/experiments/rt-live/memory-imports-20261019-01-data/inputs.csv).

```sh
python3 tools/rt.py source --manifest MANIFEST --component-closure [recorded options]
python3 tools/rt.py run --plan PLAN/plan.json --work FRESH_WORK --out RUN --guest-jobs 1
python3 experiments/rt-live/memory-imports/analyze.py \
  --raw results/rt-memory-imports-20261019-01 \
  --out archive/experiments/rt-live/memory-imports-20261019-01-data
```

The61 core CSVs total268,276 bytes; each is below1MB. The corrected reader also
retains the initial setup/report errors as diagnostics, without new guest credit.
This change adds no per-call selection operation. Existing dispatch cost,
arbitrary-stack quiescence, layout migration, physical code reclamation and
joint shared-write inversion remain unmeasured or unaccepted.

Landed evidence: `8353534b2`. After push, retired 31,328 own
completed regular files/79 symlinks, 1,838,060,101 logical
bytes. All 61 core CSVs reproduce byte-for-byte from CRC/member-SHA-checked
outputs.zip before and after deletion, with zero new compiler/KVM calls.
inputs.zip retains the scoped source, original/native image inputs, exact tools,
programs, applications, databases, configurations and plans. source-versions.zip
retains the initial/corrected-run/final host-checked source variants. Two RT build
roots remain, each below 3 GB. [Cleanup](../../archive/experiments/rt-live/memory-imports-20261019-01-data/retirement.csv).

Largest older inactive RT outputs retired first: the pushed register-refresh
outputs.zip (16,533,633 bytes), after all 17 core CSVs reproduce exactly.
Its analysis, extract, inputs and earlier-receipt archive remain;its complete
output archive is no longer available. The previous memory-source output
archive also reproduces all 31 core CSVs exactly with the updated reader,
including its historical pre-fix host fixture.

On the subsequent version-handoff step `744dfba4c`, retired this run's pushed
outputs.zip (36,146,634 bytes) after all 61 core CSVs reproduced byte-for-byte.
The analysis, extract, inputs.zip and source-versions.zip remain. Earlier complete
output-replay statements describe the pre-retirement state;this old outputs.zip
is no longer present. Selected __vm trust/callback diagnostics remain as older
next-step inputs in the later run. See its
[retirement receipt](../../archive/experiments/rt-live/memory-versions-20261019-01-data/retirement.csv).
