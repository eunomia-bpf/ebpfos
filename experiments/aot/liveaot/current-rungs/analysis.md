# Whole-source live transaction intake and current-rung checks

Question: can the existing live check consume the current real-rung producer
transaction, exercise every configured workload, and preserve the distinction
between publication, rollback and source text already retired after boot?

Setup: the matched image paths and workload authorities remain the existing
rung-1 and rung-2 measurement configurations linked by `config.json`. The
source probe runs outside the Linux function path. The generic test now accepts
the producer's complete `entries.json`, or reuses its prepared `image.tsv`,
instead of adding selected startup/scalar entries to a whole-source producer.
Historical focused inputs retain their prior route. Native oracle mode stages
only its matching observer and workload files. Every configured workload runs
before, during and after the transaction, comparing stdout and stderr. Scoped
checks also keep an unselected peer running and require its original bytes
through every phase.

The current AOT51 entry diagnostic still fails loading object-3 with -2,
before publication. Its scoped check fails even earlier: sysfs has no cgroup
root, and mkdir returns Operation not permitted. Its captured configuration
has CGROUPS and EBPFOS_PTVIEW disabled. The canonical rung-2 configuration also
omits both mechanisms. These frozen binaries cannot supply successful scoped
selection; the full-source variant must qualify the required existing kernel
features. No frozen image, compiler or native capture was replaced here.

The actual current rung-2 producer lists 25,877 entries whose original object
files total 21,336,663,984 bytes. This is an input-payload diagnostic, not a
coverage number. The existing read-only block transport still extracts its
tar into guest RAM, so merely selecting that transport cannot fit these raw
objects in the owning 2-GiB boot guest. The first own host attempt was stopped
before a completed test or guest while correcting transport; its replacement
was cancelled while still queued, with no child. Neither supplies a compiler
or verifier verdict.

The existing preparation module can now pack every object into the same plan.
The same loader reads raw or gzip input into one original ELF buffer, keeps it
through every normal/trusted retry and frees it after libbpf closes and program
descriptors are retained. The exporter includes this loader and releases the
same backing buffer at its existing per-object close. No function, component
or source byte is removed, and no execution-path instruction is added.
The current producer is being packed in one host job; its full-image
publication and restoration remain unproved at this checkpoint.

Source lifetime already prevented publication into freed init text. Preparation
now preserves the compiler-confirmed all-init cause in the existing
functions.tsv reason column, and loaded receipt copies expose
`reason: "retired_init_text"`. Every such program still reaches the verifier
and JIT and has an actual program ID. Ordinary unbound/table-only programs do
not acquire this reason. Measurement can distinguish a known lifetime cause
from missing publication evidence, including a definition with both retired
and resident copies.

| Check | Result |
|---|---|
| Canonical Native49 configured workloads | Pass, 11.24 seconds |
| Canonical Native42 configured workloads including TCP/Unix | Pass, 21.15 seconds |
| Historical scoped continuing worker plus unselected peer | Pass, 16.83 seconds; focused diagnostic only |
| Matched packed/raw tier transaction controls | 3 KVM passes, 37.34 seconds |
| Canonical AOT51 entry diagnostic | Fails before publication, load -2 |
| Canonical AOT51 scope diagnostic | Fails before loader, required kernel features absent |
| Whole AOT45 transaction | Not executed; scalable complete input preparation in progress |

The tier controls retain their existing three outcomes. Gzip success and failed
workload cases preserve original ELF bytes, normal-verifier refusal followed
by trusted retry, returned values, publication and rollback. The raw case
still reports the actual ABI publication failure. Loaded init copies carry
the lifetime reason and null publication. An earlier Native2 fixture attempt
failed because that image omits module BTF; its three failures remain separate
from the supported matching image/module qualification. Raw logs and CSV rows
retain every failure and interruption.

Conclusion: generic whole-producer intake, complete workload checking,
unselected-peer checking and lifetime receipts pass focused controls. Current
real-rung replacement, scoped selection and their measurement count remain
open. A passing historical control does not qualify the canonical full image.

Publication note, 2026-11-03: the ten qualified LIVE-owned implementation,
test, interface-documentation and experiment paths in this step were staged
explicitly. The first commit encountered a live index lock; while retrying,
another workstream consumed those staged paths into INDEX commit
`651363522f2d93cc05faa5c49db4174ce198b2cd`. Their contents remain intact. This
explains the incorrect workstream prefix without relabeling that history. No commit
was reset, reverted or rewritten; the following LIVE commit records the
actual ownership and qualification forward-only. I exposed my staged work
by using the main shared index during the retry; the existing private-index
commit_selected helper is used for subsequent changes.


## Packing performance and continuation

A real completed 20,916,112-byte input object took 0.64 seconds to read,
0.049 seconds to decode frames and 14.29 seconds to compress with gzip's
standard level. The current three largest completed objects supplied six
paired timings (two repetitions per object). Default compression took
65.31 seconds in total; level 1 took 4.85 seconds (13.47 times
faster), with 13.14% more packed bytes. Every result decompressed
byte-for-byte to its original ELF; `compression.csv` retains the full pairs.
These are actual producer-input diagnostics, not an end-to-end throughput or
coverage claim. They justify level 1 in the one shared packing implementation.

The same implementation now reuses a completed packed object only when a
streaming comparison restores every original byte, including end-of-file.
Partial or stale staging is regenerated from the original input, with no hash
or refusal of the program. The existing success KVM case covers reuse without
rewriting, deliberately truncated staging followed by recovery, normal/trusted
loading, publication and rollback; it passes in 6.38 seconds. A temporary
Python list-refactor syntax error was corrected before any guest started; its
collector failure is retained in the raw syntax log.

The default-level owner was stopped with SIGINT after this qualification and
A/B, preserving its completed objects in place. The same complete current
rung-2 producer is continuing under the qualified packer; no competing writer
or selected subset was started. Its final packed size and any real full-image
transaction remain pending at this checkpoint. Canonical input objects remain
tied to Native42/AOT45 and cannot qualify a different scoped kernel variant.


## Complete producer preparation

The resumed owner completed every one of the 25,877 unique current rung-2
producer objects, with no subset or input replacement. The existing plan,
frames and function metadata plus packed objects occupy
6,507,836,842 bytes, versus 21,336,663,984 bytes of original
objects alone. The resumed run took 2491.36 seconds, including
validation/reuse of the preserved prefix. Raw terminal receipt:
`results/live-scope/current-rungs/rung2-pack-result.json`; plan:
`/var/tmp/live-packed-rung2/image/image.tsv`. This is complete preparation, not verification,
publication, restoration or a live-replaceable count.

The temporary cache remains tied to the canonical Native42/AOT45 input set.
Those binaries already lack scoped-mapping features and retain the known weak
symbol path. No long whole-image guest was launched just to rediscover those
known faults, and current shared memory also holds further heavy work. Newly
qualified scoped images must consume their own matching complete producers
through this same implementation. The old canonical cache can be retired as
rebuildable staging after its handoff; original source objects and captures
remain untouched.

Full-producer LIVE launches use the loader's existing --keep-native policy,
matching the exporter: every object is attempted, and only an observed JIT
failure can retain the original component. The test requires the actual
native_error/native_rejection and null publication for those copies. Other
errors still fail. Historical focused inputs retain strict loading. This does
not turn a dynamically rejected original AOT-eBPF row into a known native or
live-replaceable row; measurement preserves the original-image distinction.

A 68.382-second Coder agent disconnect was observed during preparation. The
original owner continued and completed without replacement or a Workspace
restart. Its cause remains unknown; the transport observation is not a
compiler/verifier result or evidence of OOM.


## Matching repaired Native2 inputs

The same shared producer has also completed all 21,236
entries from NUMS's repaired Native2 preparation. Its 21,236
packed objects, plan, frames and member metadata total
1,675,842,894 bytes; preparation returned 0 in
674 seconds. The reusable input root is
`/workspaces/LIVEAOT-inputs/native2-live`. Original entries remain authoritative
under `/workspaces/nums-inputs/build/repaired-prepared`; the working matching
core observer is retained under the input root. The loader is the qualified
shared binary. No new kernel build tree or selected-body preparation is used.

`live.json` refers to the owning `repaired-native/workloads.json` rather than
copying its workload or image fields. The existing LIVE check accepts this
boot-recipe reference and uses its runtime resource fields only for a complete
producer load. Native oracle mode keeps the owner's 2-GiB, 180-second boot
settings. The declared full-load setup is the existing whole-runtime 16-GiB,
21600-second allocation; it is not the boot-comparison window. No guest is
started until the matching full AOT image passes boot parity and shared
resources permit the requested load. These inputs alone establish no new
running, verified or live-replaceable count.


## Continuous observation without resident raw logs

The existing worker and unselected peer now send every phase-associated
1040-byte observation through standard BusyBox gzip streams. Their independent
exit receipts are checked. Host validation streams both the guest's gzip and
the export wrapper, compares all 256 values against one packed expected
payload, and keeps each required entry pattern. No sample, sleep, size cap or
changed observer ABI is introduced. The existing historical scoped KVM control
passes in 12.81 seconds; this qualifies observation plumbing, not a full-image
scope claim. Matching Native2 native oracle then passes in 7.76 seconds.

The completed temporary canonical-rung2 packed cache was retired at
2026-11-03T11:57:51Z after its report was pushed and an open-user check found
none. Its original producer remains authoritative and intact. The reusable
matching Native2 input remains durable under LIVEAOT inputs. The retention
receipt names the exact retired cache; no active guest or producer used it.


## Whole repaired rung-1 load reaches target binding

The actual matching Native2 full AOT#4 passed its owning boot parity, then the
existing full LIVE entry check consumed every one of the 21,236 matching
producer entries. The native oracle passed in 7.76 seconds. The AOT transaction
terminated after 4061.92 seconds with all 21,236 programs loaded: 2,042 verified,
19,194 trusted, zero retained native and zero load pipeline bugs. The last
loaded target was `trace_raw_output_initcall_start`, program ID 61669.

The next step failed while resolving native target `entry_prepare` with `-2`
(ENOENT), before any publication syscall. That copy was actually loaded trusted
as program ID 61331, with no target BTF ID. The transaction receipt reports
`returncode=-2`, linked/restored entries zero, and publication/restoration error
zero because neither operation was attempted. These zeros do not establish
publication success. The full running-definition replacement and rollback
remain unproved. No repeat of this long guest is needed to reproduce the
binding-stage evidence.

Both actual Native2 native and AOT final ELF BTF contain the same 21,079 FUNC
names; 149 resident producer targets, including `entry_prepare`, lack a native
FUNC identity in both. The final AOT ELF retains its native text symbol.
This is not a justification to invent a public C ABI or filter these programs:
compiler-private bodies must participate through their real holder closure.
That existing compiler mechanism is being repaired by the entry workstream. The
complete original producer inputs and full failed transaction remain retained.

Raw evidence is under `results/live-scope/native2/aot-entry-full/aot-entry/run`
(`transaction.json.gz`, `owner.log.gz`, `owner.err.gz`) and the matching full log.
The cgroup OOM-kill counter was 4 both before and after; it predated this job.
There is no observed increase attributable to this transaction. Direct existing
QMP reads showed the BPF IDR cyclic allocation cursor advance during the run;
that was allocation progress, not a publication or retained-program count.

## Superseded-output cleanup and REVIEW-046

At 2026-11-03T14:29:04Z, eight completed Scope trial staging directories under
`/var/tmp` were removed after current configuration/symlink and live process
reference checks. Reclaimed allocated space was 995,328 bytes on the node and
zero bytes on the Workspace PVC. Current Native2 durable inputs, native oracle,
full failure receipts, current fixture and LIVE Kbuild were preserved. Exact
per-path sizes and absence after removal are in
`results/live-scope/current-rungs/cleanup-result.json`.

REVIEW-046 is already implemented: current `kernel/ebpfos/views.c`
`task_view_prepare` calls the authoritative `bpf_entry_text_location` and uses
its ftrace ownership flag. Kernel commit
`69d81c4f186ef361df0bd9c1e1663b56e9d6c0e0` introduced that sharing on
2026-10-31. No duplicate site decoder or new fix was added. Applicability was
checked against root HEAD `46ae60bbb18fc8a97ab6aaa8c7f1fab28dcd2b53` and kernel HEAD `0bd8f9552cac6c284b6b565f419af1680d2533b3`.


## Binding-stage receipts after the full-image failure

The existing loader now records each attempted native target binding as
`load.target_binding.error`, with zero on successful resolution and the actual
errno on failure. Unattempted bindings remain null. The transaction also records
whether its owning publication API was invoked; before that call, publication
records remain null. This preserves the distinction exposed by the actual full
image: all bodies can load, yet target binding can fail before publication.
The failed full receipt is preserved unchanged; no field was retroactively
invented for that historical run.

The same three existing tier KVM controls pass in 48.52 seconds. Within the
existing failed-publication item, an additional transaction actually loads all
three programs, fails missing target binding with -2 and publication unattempted,
then the original ABI mismatch actually reaches the kernel and fails publication
with -91. Both preserve the original native probe. Success and workload-failure
controls still prove publication and restoration. Raw results are under
`results/live-scope/current-rungs/binding-qualified`; this is diagnostic contract
qualification, not a full-rung replacement claim. The original full-image loader
binary and matching full inputs are retained while the newly built control loader
lives in its own temporary qualification directory.


The binding receipt implementation and qualification landed in
`44b4e90512fcf92fb4b4662070979aca59612792`. Its exact code patch excluded the
foreign field-authority edits in `image_link.c` and `image.py`; those remained
uncommitted and intact. That commit also included a preexisting 13-line
field-authority paragraph in the shared `runtime/link/image.md`, because the
document patch was taken against HEAD rather than its pre-edit snapshot. This
was an ownership mistake in documentation only. Its text is retained and its
actual commit location is disclosed here; history is not rewritten and the
field-authority implementation was not staged by this workstream.


## REVIEW-045 regression on the real full AOT image

The existing canonical function control passes on the versioned full Native2
AOT#5 image in 7.29 seconds. This is the same historical four-body control
owned by `experiments/aot/liveaot/config.json`, unchanged: three startup bodies
and `hex_to_bin`. Its capture predates Native2; no new body selection, new
source body or reduced candidate producer was created. Only the image recipe
points to the existing full AOT#5 and its native workload authority, and the
observer is the matching previously qualified Native2 core observer. This is
a cross-capture mechanism regression for the consolidated entry-site table,
not full-producer acceptance or measurement number 5.

The actual receipt has four trusted programs loaded, two resident entries
published and restored, and return/publication/restoration error zero.
`hex_to_bin` and `__pi_startup_64_load_idt` carry actual entry-link publication
and restoration. The two compiler-confirmed retired init bodies stay loaded
but unpublished with their lifetime reason. The existing test validates all
256 scalar results, every continuous phase-associated observation, entry-byte
restoration, and the owning BusyBox/virtio outputs across the transaction.
The native oracle was already qualified in 7.76 seconds against this unchanged
Native2 image, observer and workload authority; it was not redundantly rerun.

Raw results: `results/live-scope/current-rungs/review045-control`. The real
full image remains `/workspaces/LIVEAOT-inputs/single-entry-table/aot.bzImage`;
AOT#4 and its failed full transaction are preserved. The only complete matched
Native2 producer is still the 21,236-entry intake. Repeating it before the
compiler-private holder closure repair would reproduce the known binding
failure, so no full repeat was launched. The next full candidate must retain
all source definitions and use its repaired holder composition through the
existing shared loader and measurement path.


## Real scoped network Native#8 capture and oracle

The owning rung-2 fragments (`busybox-minimal.config`, `aot-minimal.config`,
`aot-network.config`) plus the existing `liveaot/scoped.config` were resolved
through the existing `tools.aot.rung` producer. They enable CGROUPS, PTVIEW and
AUTOBIND alongside the base ORC/stacktrace support, IPv4/TCP, Unix sockets and
virtio-net. No feature was added solely for a test. The existing native-only
`tools.aot.build` phase completed as Native#8 in 1818 seconds, using the owning
rung's two-job default in the one `/workspaces/LIVEAOT-inputs/build` directory.

The active Source7 compiler reads retained `scoped-rung1` source modules,
Native ELF and frozen compiler tools, not Kbuild frontend inputs. Its observed
active child file descriptors had no Kbuild reference. The existing build
module supports reuse: a later retained AOT link restores its requested
configuration and bypasses native frontend archives through `reuse_native`.
Source7's retained input inodes, sizes and modification times stayed unchanged
across this build. Its deferred libbpf/objtool helpers remain available. No
second Source7 owner or new Kbuild tree was created.

The complete matching Native#8 cohort is retained under
`/workspaces/LIVEAOT-inputs/scoped-rung2`: original pre-objtool native object,
Native ELF/image, optimized whole-source IR, separate non-LTO C modules and
their producer list, actual config/build flags, matching core observer, boot
feature table and owning workload recipe. Its allocated size is 648,032,256
bytes at the recorded handoff. Start and native-built source commits plus
concurrent drafts/untracked source are retained under
`results/live-scope/scoped-rung2-native`; no clean-source claim is made.

The existing native function oracle passes in 16.16 seconds on this image.
The original BusyBox, virtio console/block and network workloads pass across
all three observation phases, including virtio-net packet exchange, loopback
HTTP/TCP and Unix-socket syslog delivery. Every scalar observation remains
correct. This is the real scoped-network Native oracle, not AOT or per-view
replacement acceptance. No Source2 expansion, AOT export or AOT image has yet
been produced for this cohort. Shared PVC free space was 18 GB at handoff,
while Source7 and the existing holder intake continued; another full Source
expansion requires resource coordination rather than duplicating those jobs.

The core no-instr guard is present in this Native build, and the real
`smp_text_poke_int3_handler` lies inside its no-instr range. The native image
has only undefined weak entry-table symbols and no function tracing entries.
A native-only refusal therefore cannot distinguish the guard from missing
patch space. Module BTF is disabled in the owning config, so the existing
module call-site test is inapplicable. No module-BTF feature, new control mode
or false guard-runtime qualification was added. That qualification remains
pending a real AOT candidate with the handler reservation.

## Boot-feature completion tolerates reboot console interleaving

The matching Native#8 feature helper read every feature word and returned zero,
but the first host parse rejected a split shell end marker: reboot printk
appeared between `FEATURE_GU` and `EST_END`. The actual data were complete.
The existing capture producer now closes the result using its existing helper
status, terminal QEMU status and complete unique feature-word set; redundant
begin/end console markers are no longer acceptance conditions. No sleep,
new transport, wrapper, model or program selection was introduced.

The same real Native#8 capture then passed. Replaying the exact existing
parser against the original failed guest log also passed and produced a byte
identical complete feature table. Failed and successful raw logs and the replay
receipt remain under `results/live-scope/scoped-rung2-native`. The cgroup
OOM-kill counter remained 4 before and after the Native build. No M4 total is
inferred from this Native capture or these feature transport checks.


## Full entry check follows actual publication placement

The existing LIVE test now reads the actual prepared entry and operations
plans when checking transaction receipts. Every loaded standalone private or
retired init root still requires a real program ID, but its unbound load does
not require publication. Actual direct and table bindings still require both
publication and restoration. This follows producer placement without dropping
any input or treating successful loading as source-instance replaceability;
private definitions need their actual holder-copy evidence in measurement.

The unchanged canonical function control passes on the real full AOT#5 image
in 13.50 seconds with this check. This qualifies the shared assertion change,
not a new source cohort or M4 total. Raw results are under
`results/live-scope/current-rungs/placement-plan-control`. The corrected full
Native2 intake is still owned by Entry and will use this same runner after its
whole producer transaction is complete.


## Superseded Native8 capture retired under disk pressure

The completed Native8 scoped-network capture was superseded by the active
recorded network capture in the same existing Kbuild. Its oracle and feature
evidence were already pushed in 5a375cacbf103cf1aa816470b32729d51bf35ba7.
After verifying no live process argument or file descriptor referenced the old
capture, the workstream removed `/workspaces/LIVEAOT-inputs/scoped-rung2`, reclaiming
648,032,256 allocated PVC bytes. Its completed observer SDK, oracle scratch and
feature-parser replay scratch reclaimed another 704,512 allocated node bytes.

The active `scoped-rung2-recorded` capture, Source7 frozen inputs, corrected
Native2 intake and current full-transaction dependencies were preserved. The
existing config names the actual active successor explicitly as unqualified.
Raw path and allocated-byte receipts are `cleanup-native8-result.json` and
`cleanup-native8-node-result.json` under the existing raw run. This cleanup
changes no compiler or runtime behavior and establishes no M4 coverage.


## Superseded failed Native2 packed corpus retired

The old complete Native2 transaction failed before publication; its raw receipt
and analysis remain. The next complete transaction uses the corrected private
provider intake. After Scope confirmed that neither its current control nor
the corrected runner reads the old packed corpus, a process argument, working
directory and file-descriptor check found no live reference. LIVE removed
`/workspaces/LIVEAOT-inputs/native2-live/image` and its parent image.tsv symlink,
reclaiming 1,806,249,984 allocated PVC bytes across 42,475 files. There were no
shared hardlinks. The exact receipt is
`results/live-aot-receipts/cleanup-next-transaction.json`.

The existing Native8 cleanup record above and the separate initial-intake
object cleanup retain their own receipts. Active provider files and symlink
referents, corrected intake, Source7 and the recorded network build remain.
This retirement supplies no publication, restore or M4 evidence.


## Original native optimizer observations are retained coherently

The original Native2 and Native7 captures do not supply frontend inliner
records paired with their original optimizer inputs. DWARF ranges or a later
compiler replay cannot fill this gap. The existing native build now uses
Clang's native saved inputs and optimization records whenever its existing
`native_ir` capture is requested, and retains the actual LTO preopt input and
inliner records alongside the optimized Source module. The original Kbuild
archive traversal records every actual C producer and its frozen command in
`link.json.native_inline_inputs`; missing pairs remain explicit nulls, and
actual empty YAML remains empty. No function is selected or filtered.

The original native per-TU inputs are copied before the existing non-LTO
Source replay, whose observation flags are removed to prevent overwriting
Native evidence. Preprocessed text and generated assembly scratch are removed
after their compiler has finished. Finalizing observations from the same
retained build uses the existing archive visitor without compiler replay.
Later retained-native AOT links preserve this owning receipt. The loader and
ordinary call paths acquire no new work.

The existing host control checks actual Clang frontend and LLD inlining
records, original preopt calls and source scopes, an actual empty YAML,
byte-identical retention and subsequent read-only receipt finalization. It
passes in 15.12 seconds. The initial diagnostic exposed LLD18's separate-value
remark option syntax and failed before a valid link; its log is retained.

The same existing LIVE Kbuild produced a fresh whole scoped-network Native
capture in 3,290 seconds. All 1,130 actual C frontend producers have their
original input and remark pair, including 50 actual empty YAML files. Its
actual LTO preopt input is 185,798,584 bytes and its YAML is 85,128,259 bytes.
The frozen cohort allocated 1,504,727,040 bytes before adding the matching
observer. These are producer-artifact diagnostics, not measurement coverage.
The matching existing native oracle passes in 25.67 seconds: configured
BusyBox, virtio console/block, virtio-net, TCP and Unix workloads match through
all phases while the scalar observer continues. The first oracle invocation
omitted pytest's required `--guest` flag and deselected the item; it launched
no guest and supplies no acceptance. Its corrected invocation and original
log remain separate.

The in-flight capture loaded its producer before receipt enumeration was
added, so its owning receipt was finalized by the same visitor against the
same retained original artifacts, without a compiler replay. Raw evidence is
under `results/live-scope/scoped-rung2-recorded`; durable inputs are under
`/workspaces/LIVEAOT-inputs/scoped-rung2-recorded`. The OOM-kill counter stayed
4. Scratch retirement was not byte-accounted, so no speculative scratch size
is added to cleanup totals. Original Native2/7 evidence stays unknown where
provenance is missing. Source expansion remains deferred for the corrected
full Native2 entry/rollback transaction; no M4 total is inferred here.

The same recorded network Native image also passed the existing matching
boot-feature capture. Its complete 768-bit sidecar is retained in the owning
cohort, with raw guest output under `scoped-rung2-recorded/features`. The
producer received stdin from `/dev/null`, preserving terminal status
bookkeeping after QEMU exited. This supplies the real machine input for a
future matching Source compile; that expansion remains deferred.


## Loader recovered after the storage eviction

The Workspace container was replaced by its existing lifecycle after a
confirmed ephemeral-storage eviction. The old and replacement Pods used the
same node and persistent volume. This is not an observed compiler, verifier
or JIT rejection, and no LIVE restart or OOM cause is claimed. The original
corrected census and pool preparation both left durable success receipts;
pool preparation finished in 3,866.56 seconds, so it needed no replay. Its
21,236 root records, 242 actual pool objects and source-origin metadata
remain intact in the canonical `prepared-private` input.

The node-local qualified loader was lost. The older durable loader survived,
so the existing loader and companions were rebuilt from the preserved shared
source and SDK without editing foreign source hunks. The same three existing
KVM tier transaction checks pass in 24.08 seconds; a separate exporter item
was skipped because no production exporter was supplied and is not claimed.
The rebuilt qualified binary now occupies the existing durable
`build/packed/image-link` path. The actual tested source drafts, compiler
version, build, memory/counter records and guest receipts are under
`results/live-scope/current-rungs/recovery-loader`. These checks qualify the
loader, not a new kernel header/guard or a whole-image live count.

The complete corrected transaction is next after recovery of its typed-holder
catalog. It reuses the cleared `native2-live/image` directory and the existing
full entry runner, preserving every root and actual publication role.


## Retiring superseded originals after successful pool preparation

After the canonical full pool command succeeded, the existing retirement module
removed 35,094 obsolete phase-1 `program.o` and phase-2 `compiled.o` paths
covering 21,236 unique inodes. It reclaimed exactly 16,447,127,552 allocated PVC
bytes, with no skipped candidates and no node-byte credit. Open descriptors and
inode ownership were checked before retirement. Current programs, constant
pools, frames, IR, providers, source and transaction metadata remain intact.
The actual receipt is
`results/live-aot-native2-holder-intake-20261103/prepack-obsolete-object-cleanup.json`.

Together with the explicit retirements already recorded above, the current
cleanup reclaimed 32,326,950,912 allocated PVC bytes. Automatic scratch loss
from the storage eviction contributes zero cleanup credit. The observed volume
then had 41,476,157,440 bytes free (92% usage); concurrent writes make this a
snapshot rather than a promised remaining capacity. Full publication and
rollback are still pending.

Container recovery on November 3 interrupted Source7 again; the persistent journal retained 1,336 compiled outcomes. All 1,336 actual retained lowering keys match the current LLVM library, unchanged frozen compiler and matching Native7 feature inputs; no missing or mismatched output was found. The old outer parent and workers no longer survive these container replacements. Heavy Source resumption is held while the single critical Native2/AOT5 catalog is reconstructed and handed to the full transaction. These are partial preparation outcomes, not a live-replaceable count.

The same explicit `scoped-rung1/cache` path previously pointed at disposable `/var/tmp/ebpfos-source-cache`. Only that owned symlink was replaced with a directory on the existing Workspace volume; the shared node referent was untouched. The existing Cache implementation and keys remain unchanged and use gzip blobs plus atomic writes, with no hardlink saving assumed. Actual preserved payload is 21,631 split inputs (8,066,474,452 logical bytes) and 2,672 current lowered/object files (760,324,144 logical bytes), together 8,877,490,176 allocated bytes; free PVC space at assessment was 34,242,756,608 bytes. New terminal outputs and cache growth remain subject to actual storage observations. Raw qualification: `results/live-scope/scoped-rung1/second-recovery-input-check.json`.

While Source workers were absent, the original 4,145 wrong-recipe journal was reconciled against all 1,336 valid current rows and the existing next-read behavior. The remaining 2,809 old-only IDs had 5,618 obsolete regular `lowered.bc`/`program.o` files: no open descriptors or hardlinks, unchanged old timestamps, no finalized preparation manifest, and no selected retained-input reads. Deleting only those files reclaimed 1,579,630,592 allocated PVC bytes (1,565,423,652 logical), with 0 node bytes. Every valid current output, all split `source.bc` inputs, compiler, native/config inputs and repaired cache were preserved. The exact per-file deletion receipt is `results/live-scope/scoped-rung1/wrong-recipe-output-cleanup.json`.

This explicit Source-output retirement adds 1,579,630,592 allocated PVC bytes to the 32,326,950,912 already recorded above, for 33,906,581,504 cumulative allocated PVC bytes reclaimed in this cleanup. Automatic node-scratch loss contributes zero credit.

The lost Native2/AOT5 typed-holder catalog was reconstructed with the same retained reader binary and recorded Source/Native inputs. A container failure had truncated the first recovery output at 13,017,088 bytes; its parse-failure extract remains under `results/live-source-origins/entry-placement/recovery-interrupted`. The successful retry returned 0 in 1,807.92 s with 3,143,604 KiB peak RSS and wrote 84,406,600 bytes to the existing persistent intake's `typed-catalog.json`. Raw status and qualification are `recovery-retry-status.json` and `recovery-qualification.json` in the same result directory.

Qualification confirmed 34,272 source records, exactly 21,236 records with actual C definitions, 20,797 components and 21,746 native entries. All 465 original private-role identities match the retained original-Native authority; the 37 known nonprivate unavailable typed bindings remain a separate class. The actual AOT5 entry-image and native-symbol authority paths also match. These are metadata qualification figures. Scope is consuming this catalog with all canonical pooled inputs through the qualified preparer for one complete publication/restore transaction; Native2's absent original optimizer-input capture keeps the full live-replaceable total unknown.

The recorded native producer's original optimizer names differ from physical names when an actual object-copy command supplies a symbol prefix (confirmed on both recorded PI units). The existing paired-input reader now keeps raw LLVM/remark names and C-source identities unchanged, applying the producer's arbitrary `symbol_prefix` only when resolving a WeakAny winner in the final Source/Native namespace. Missing original prefix evidence remains an explicit input-coverage gap and cannot discard that weak owner; manual input observations retain their existing contract. No compiler intake, publication role, graph or current full-image input changed.

The existing paired/layout control used actual Clang optimizer inputs/remarks, the existing namespace tool and an objcopy-prefixed native ELF. It verified the physical winning symbol and original weak/strong C files (1 pass, 60.05 s), then also verified the missing-prefix case remains unknown (1 pass, 16.40 s). Raw commands/status/logs are `paired-prefix*` and `paired-prefix-missing*` under `results/live-source-origins/entry-placement`. These focused ownership controls do not establish full-image replacement capability.

After Scope explicitly released the canonical intake's read dependency, Entry retired the remaining owned rebuildable IR/object/constant/frame derivatives. The active packed payload is independent of those paths. The receipt `results/live-aot-native2-holder-intake-20261103/released-derivative-retirement.json` (written 2026-11-04T00:28:17.385643+00:00) records 191,366 removed paths/unique inodes and 43,171,004,416 allocated PVC bytes reclaimed, with 0 node bytes. External hardlinks still retain 4,738,732,032 bytes, which are excluded from reclaimed space; 35,094 already-absent paths were credited earlier and are also excluded.

The retained entries, typed catalog, tools, JSON/CSV/config/script metadata, all `native2-live` files and original NUMS native/IR/compiler/source captures remain protected. This released-derivative retirement brings cumulative explicit cleanup to 77,077,585,920 allocated PVC bytes. Automatic eviction or scratch loss contributes no cleanup credit. The one full AOT5 guest transaction is still running without a terminal verdict; Source heavy work remains held.


The retained scoped rung1 Source7 input cannot close the current all-copy measurement contract by finishing its old compilation alone. Its Native link receipt has no `native_inline_inputs`, original frontend/LTO pre-optimization IR or inline remarks. The retained PI `.source.bc` files are later Source replay products, not those original optimizer inputs. In the actual `0_34` start_kernel unit, split and lowered IR retain 92 and 100 inline debug locations respectively, but neither has source-owner or pre-outline gap metadata. The lowered scalar helper has an artificial scope without retained ordinary-C owners. Its existing object has no emitted-origin section. These are observed missing facts, not compiler, verifier or JIT refusals. Raw inspection is `results/live-scope/scoped-rung1/retained-origin-dependency-audit.json`; the helper witness is `results/live-source-origins/source7-frozen-helper.json`.

Source7's frozen terminal `census-unit` also predates the emitted-origin writer. The existing current terminal writer can consume retained IR and report surviving ordinary definitions, inline locations and section/type facts without changing frozen lowering/codegen. It cannot reconstruct erased inline ownership or a helper's lost pre-outline facts, and cannot turn this old cohort into positive complete-copy evidence. Its 1,336 valid compiled outcomes and all preserved split/cache inputs remain partial preparation. No remaining Source7 compilation was started for this audit. Any future preparation must explicitly use the actual Native BTF callable namespace minus the original Native's authoritative private-to-holders roles through the existing rung path; an old prepare command without that namespace would use an unsuitable all-ELF fallback.

The already captured coherent network rung2 input provides the next existing route without another Native capture. Its owning `link.json.native_inline_inputs` enumerates 1,130 distinct actual frontend producers and original input/remark pairs, with every retained command, pair and symbol-prefix observation present; 50 original YAML files are genuinely empty. The retained LTO pair is 185,798,584 bytes of input and 85,128,259 bytes of remarks. The final Source module list remains the actual linked IR and two PI modules. This cohort has no Source compiler snapshot or compilation manifest yet. Raw file/command inspection is `results/live-scope/scoped-rung2-recorded/counting-input-dependency-audit.json`.

That cohort can proceed through the existing rung API with a fresh coherent Source compiler containing the qualified helper-owner and pre-outline-gap changes. Actual emitted facts, paired-input consumption, complete required-holder bindings and a successful same-image publication/restore receipt remain necessary; retained capture flags alone prove none of those outcomes. A correspondingly coherent rung1 capture/Source run would be needed to close its old missing facts. These future jobs wait for the current full Native2/AOT5 transaction and resource release; its result alone will be consumed by the existing measurement code, and no live-replaceable number is inferred from this dependency audit.


Entry retired ten superseded owned OS-temporary derivative roots after archiving their actual source and small receipts. The existing receipt `results/live-scope/scoped-rung1/native-facts-reuse/node-derivative-retirement.json` and adjacent selection record show 21,991,424 allocated node bytes reclaimed, 0 PVC bytes, no active references and no externally retained hardlink bytes. Shared current compiler/plugin cache entries, Source7 frozen inputs, the new Native9 snapshot and every current full-transaction input were preserved.

This retirement increases cumulative explicit node cleanup from 964,046,848 to 986,038,272 allocated bytes. Cumulative allocated PVC cleanup remains 77,077,585,920 bytes. The complete AOT5 guest still has no terminal verdict at this record; no M4 number is inferred.


The complete corrected Native2/AOT5 preparation finished successfully in 1,763.806823 s with 1,319,016 KiB peak RSS. The qualified existing preparer consumed all 21,236 canonical pooled entries plus the recovered typed catalog and emitted 21,236 plan rows and 21,236 packed objects (4,936,687,563 payload bytes). It reused 3,794 of 3,795 prior cache files; the interrupted partial gzip was regenerated by the existing exact-byte cache. The final packed directory has no symlinks. Its legacy input has no `field-authority.tsv`, and `operations.tsv` contains zero rows; no nonempty authority branch is claimed. The raw preparation status is `results/live-scope/native2/corrected-final-retry-status.json`. The earlier 4.08 s finalization failure used an incorrect caller-supplied catalog path; the existing module was unchanged, and the corrected invocation reused the same directory.

The complete physical transaction was dispatched once at 2026-11-04 00:03:47 UTC after a fresh 19 GiB available-memory observation. Its current-container `oom_kill` baseline was 1, distinct from the previous container's counters. The retained configuration names the original Native2 image, actual full AOT5 image, matching observer and recovered qualified loader, with 16,384 MiB guest memory and the recorded 21,600 s transaction timeout. All 21,236 entries were consumed through the existing harness; the independent block input disk was 5,195,980,800 bytes. A client disconnect did not end the remote supervisor, pytest or VM, and no dispatch was repeated.

Finite read-only samples from the existing QMP interface and actual AOT5 ELF placed execution in `btf_find_next_decl_tag` and `bpf_native_abi_tail`; the latter's runtime callers are verifier `check_native_frames` and `check_kfunc_args`. A later sample's user address maps in the exact loader ELF to `bpf_object__close`, with other parsing/allocation locations. Raw registers and actual-image disassembly are retained beside the arm. The layout scalar-tail reader scans BTF types for each function, including malformed/conflicting-tag checks; this is a possible general reuse/indexing candidate, not a demonstrated dominant cost. No guest pause, memory mutation, helper or compiler refusal was added.

The actual full test then failed after 4,981.57 s with `run guest incomplete`. The existing export supervisor records the original VM's return code as -9 and no completed RAM export. The cgroup `oom_kill` counter increased from 1 to 2 in the terminal interval; the existing authenticated node-log path confirms a global OOM at 01:26:54.949079 UTC killed host QEMU PID 3442971 with 11,041,816 KiB anonymous RSS in the matching current Workspace container cgroup. The same Pod stayed Ready with restartCount 1. The pre-death container-to-host NSpid mapping was not retained, so attribution uses the matching cgroup, sole full 16 GiB VM, same terminal window, RSS and independent -9 receipt. The exact node extract and identity record are retained in the failed arm. No `RT_COMPONENT_COMPLETE`, transaction JSON or owner-log export was produced. Publication, restoration, workload completion and per-definition outcomes are therefore unknown, not zero or a successful transaction. The native oracle remains at `results/live-scope/native2/native-oracle/native`; the failed corrected full arm is `results/live-scope/native2/corrected-full/aot-entry`, including `fast-export-status.json` and `run-command.json.gz`. The complete packed payload, entries, typed catalog and original source/native inputs remain preserved for the next actual transaction. Native2's absent original optimizer-pair facts remain an independent all-copy M4 gap even if a later physical attempt succeeds.


The existing block-input path extracted its whole read-only tar disk into ramfs using buffered reads, which can retain both the extracted bytes and block-cache pages inside anonymous guest RAM. The same existing `stage_inputs` now streams BusyBox direct reads into the original tar extractor. It discovers the device block size and the actual guest `AT_PAGESZ`; the read size spans native pages and whole device blocks so BusyBox uses its page-aligned buffer. The pipeline drains tar padding and preserves read/extraction failures without a second archive reader, loader mode, filesystem or configured performance size. The foreign guest-memory ownership edits in the same module were excluded from this commit.

The actual installed BusyBox 1.36.1 supports direct I/O, and an observed read of the retained full archive used `O_RDONLY|O_DIRECT` with a 4,096-byte aligned read and no clearing `fcntl`; the raw trace is `results/live-scope/native2/corrected-full/aot-entry/direct-host-probe.strace`. Command success alone would be insufficient because BusyBox can silently clear direct I/O after `EINVAL`. The initial block-size-only control passed three cases in 111.52 s, but no generic alignment or memory benefit was credited to it. After deriving the native page size, the existing three KVM transaction controls passed in 160.32 s using the qualified Native49/module pair. The success arm used the block stream and actually published/restored both entries with zero publication/restoration errors; the existing failure arms retained initramfs coverage. Raw qualification is `results/live-scope/current-rungs/direct-input-aligned`.

This qualifies the transport behavior, not an actual full-input residency reduction or complete physical transaction. The next actual run keeps the same 21,236 packed entries, recovered catalog, full AOT5 image and matching Native2 inputs. Its anonymous resident memory and transaction/workload receipts must decide whether this removes the observed duplicated residency. No shared file-backed RAM, extra archive compression, new image or separate trial pipeline was introduced.


Scope removed the failed full run's rebuildable node-local input archive after its failure receipts were pushed. The preserved canonical packed payload remains the source for the next full run. The receipt `results/live-scope/native2/corrected-full/input-disk-retirement.json`, observed 2026-11-04T03:41:47.524728+00:00, records 5,196,255,232 allocated node bytes reclaimed, 0 PVC bytes, one link and no open references. This adds to the previously recorded 986,038,272 node bytes for 6,182,293,504 cumulative allocated node bytes reclaimed; cumulative PVC cleanup remains 77,077,585,920 allocated bytes.

The same complete AOT5 transaction was restarted by Scope at 03:43:05 UTC using all 21,236 inputs and its preserved native oracle. Its result is pending and is recorded by the transaction owner; this cleanup contributes no replacement or restoration evidence.


After the published provider-index repair was qualified, Entry wrote Native9's replacement `2904af5c26` compiler-source snapshot and updated the existing queued Source/API references before retiring the unreferenced old `33f94b281b` snapshot through `retire_build_outputs`. The actual receipt `results/live-scope/scoped-rung2-recorded/old-compiler-snapshot-retirement.json` records 43,507,712 allocated PVC bytes reclaimed, 0 node bytes and no active references. Original Native9 inputs were preserved.

This is explicit gross retirement: the replacement had already consumed disk space, so the retired byte count is not a 43,507,712-byte net increase in free volume space. Cumulative gross allocated PVC cleanup becomes 77,121,093,632 bytes; cumulative allocated node cleanup remains 6,182,293,504 bytes. The full retry is held before QEMU launch while available memory is below the required threshold; its existing staged payload is preserved. No Source job or M4 receipt is claimed.

The existing prelaunch memory wait now discovers initial RAM from the actual QEMU command, including nested retained launchers and `size=`/suffixed forms. An initial guest over 8 GiB requires a fresh 12 GiB available reading; guests at or below 8 GiB retain the existing 6 GiB behavior. Hotplug `maxmem` does not change the initial allocation. Both GuestProcess and its fresh exec launcher pass the real argv, so a controller-start observation cannot substitute for the launch-time check after staging. This implements the maintainer's existing large-job rule without a new slot, cap, memory configuration or blanket 12 GiB threshold.

The existing lifecycle host item passes four controls and six threshold subtests (pytest 7.84 seconds; complete host command 15.24 seconds), covering small guests, exactly 8 GiB, over 8 GiB, outer Python `-m`, and hotplug capacity. The existing 512 MiB KVM poweroff control passes on LIVE AOT5: guest-ready observed, real poweroff exit zero, no forced host reclamation, with a 9.299-second guest lifecycle (complete test command 18.68 seconds). Raw commands and results are under `results/live-kvm-large-memory-start/`. No second full guest was launched and the preserved paused full transaction was not signalled. The foreign host-command memory-selection and PID-readiness edits remain separately owned and are excluded from this step. This prelaunch check does not establish sufficient memory throughout a shared run or resolve every dynamic global OOM; full-image publication/restoration remains separate.

A follow-up removes the unnecessary copied QEMU default-RAM value: without an explicit memory option the helper directly keeps its existing small-job threshold. The repeated existing host control passes four tests and seven threshold subtests (pytest 6.11 seconds; full command 18.81 seconds), including no explicit `-m`. The repeated existing 512 MiB KVM poweroff control passes in 4.80 seconds. Raw follow-up receipts use `host-default-cleanup` and `small-kvm-default-cleanup` under the same result directory. No full transaction or later shared-memory outcome is claimed.


Entry retired 35 obsolete Source7 backend object/archive intermediates through the existing retirement API after confirming no active argv, memory-map or file-descriptor references and no external hardlinks. Actual binaries, runtime libraries, source, CMake/Ninja/dependency receipts and all protected inputs remain retained. The receipt `results/live-scope/scoped-rung2-recorded/backend-dependency-audit.json` and its `backend-dependency-audit/intermediate-retirement-selection.json` record 4,030,464 allocated PVC bytes reclaimed and 0 node bytes. Cumulative explicit allocated PVC retirement is therefore 77,125,124,096 bytes; cumulative allocated node retirement remains 6,182,293,504 bytes. These are cleanup figures and add no live-replacement evidence.


The unchanged complete Native2/AOT5 transaction was retried once with the qualified direct-input path at 2026-11-04 03:43:05 UTC, initially observing 18 GiB available and current-container `oom_kill=2`. The same 21,236 entries and 5,195,980,800-byte input disk were retained, with 16,384 MiB guest memory. Resource holds affected only the identified owned controller/VM; the staged input and process state were preserved rather than rebuilt. A later parent pause arrived after the VM had started, so the confirmed VM was also stopped; both original processes resumed at 04:13:52 after a fresh 17 GiB observation. The raw hold/resource timeline is `results/live-scope/native2/corrected-direct-full/resource-hold.json`. The GNU timeout remained a live 21,600 s realtime timer during these holds.

The warm launcher had waited at the old 6 GiB threshold, as shown by the retained pytest stdout. The subsequently qualified existing large-guest guard (853d085bc9 and 23316668c5) uses actual QEMU configuration and the required 12 GiB threshold for guests above 8 GiB; it cannot retroactively change an already-executed launcher. The unrelated uncommitted `needs_guest_memory` hunk was preserved and was never owned or committed by LIVE Scope.

Direct reads showed a partial residency reduction: at about 2.52 GB read the VM used 2,920,296 KiB RSS, versus 5,458,924 KiB in the earlier buffered run at about 2.55 GB. The existing raw timeline contains the direct observation; `partial-residency-comparison.json` identifies the earlier operator transcript source explicitly. This is a matched-byte partial diagnostic, not the complete input/JIT peak or a successful transaction. The direct VM continued reading, but no terminal transaction export was obtained.

The actual test failed after 3,888.49 s with `run guest incomplete`, and the existing export supervisor records QEMU return code -9. Node logs confirm a global OOM at 04:47:51.073354 UTC killed the matching Workspace QEMU (host PID 50878, 4,088,328 KiB anonymous RSS). The container-to-host NSpid mapping was not retained; the node cgroup, 16 GiB VM, terminal window and independent supervisor receipt provide the retained attribution. The counter rose from 2 to 5 during the attempt, with other recorded intermediate victims; that increase must not be treated as three kills of this VM or attributed to another workload owner from process names. The Workspace did not restart in this window. Raw terminal evidence is `corrected-direct-full/aot-entry/{fast-export-status.json,node-oom-0447.json,node-oom-0440-0447.txt}` under the same result root.

No completed RAM export, transaction JSON or owner/workload receipt was produced. Publication, restoration and all-copy M4 outcomes remain unknown. The complete packed payload, entries, typed catalog and original images remain preserved. The next resource-path candidate keeps direct reading, the same image/input and 16 GiB size, and investigates the installed QEMU's shared file-backed RAM with actual allocated backing plus input/staging bytes measured against the existing node-scratch budget; it adds no alternate archive reader or transport. This candidate has not yet been executed at this record.


Native9's existing `hub_sources.build_all` tools-only stage started at 2026-11-04T04:41:36.012553Z from the published `2904af5c26` compiler-source snapshot, with the existing jobs=2 setting and a fresh 12 GiB available-memory observation. Source7's older backend was not treated as equivalent: six recorded backend build inputs differ, and its old cache records are absent. Nine tool builds completed with return code zero and nine cache records remain available for the same-input resume. The backend and complete compiler build did not finish; no Source compilation was started. Actual commands, output/cache inventory and SDK state remain under `results/live-scope/scoped-rung2-recorded/compiler-build*` and `compiler/build/`.

When shared available memory fell, Entry stopped only its own controller and terminated its own compiler children, retaining completed outputs. The confirmed stopped controller was then terminated without continuing the build queue: signal 9, outer shell exit 137, final controller absent. The interrupted summary preserves the two observed zombie-child wait statuses (signal 15); other individual child return codes and peak memory were not measured. The durable immediate prebuild and first midbuild OOM counters are both 4. An earlier message incorrectly used an older pre-wait counter of 3; the timed 04:40:49 global OOM precedes this build's start and is not attributed to it. `compiler-build-interrupted-summary.json` and `compiler-build-active.json` record resource interruption, not compiler refusal or completion, with automatic resume disabled. The separate full-image failure remains Scope's receipt; this tools preparation supplies no live-replacement result.


The existing replacement test now passes the full producer's declared runtime QEMU options through to the existing guest helper and uses the same declared memory/backing profile for its native oracle. Native mode still stages only its observer and configured workload inputs, and retains the owning boot workload timeout rather than the long program-loading timeout. Historical focused inputs keep their boot resource path. This supplies the installed QEMU's existing shared file-backed RAM after two real anonymous-QEMU OOM terminations; it changes no source membership, compiler/verifier decisions, loader, archive format or guest RAM size. The current configuration's paired AOT ELF path was also corrected to actual AOT5; the prior copied configuration is archived with the failed direct attempt, and the original producer-input authority remains unchanged.

A diagnostic Native2 oracle under strace did not satisfy the TSC contract (97.86 s, `tsc-early` before/after); no workload qualification is credited to that failure, and no cause is assigned to tracing or the memory backend alone. The same configuration without diagnostic tracing passed the existing real Native2 BusyBox/virtio/observer oracle in 17.07 s, with the original clock checks. Raw results are `results/live-scope/native2/shared-ram-native-oracle` and `shared-ram-native-oracle-untraced`. The configured 16,384 MiB size is unchanged and QEMU receives `memory-backend-file` with `share=on`; no preallocation option was added.

The actual trace records a 17,179,869,184-byte `MAP_SHARED|MAP_FIXED` mapping of the temporary regular-file backend. A live observation recorded 23,120 KiB anonymous RSS, 401,100 KiB file RSS and 387,305,472 allocated backing bytes, while the file's logical size was 16 GiB and its link count was zero. The observed mapping is retained in `observed-mappings.json`; the trace confirms the backing file is unlinked and held by the running QEMU. This establishes the resource class and a real native workload result, not a complete replacement transaction or full-input peak. The actual backing inode allocation, existing 5.196 GB input disk and staging footprint remain subject to the workstream's 15 GB node-scratch budget during the next same-image complete run. No second transport, archive reader, resource cap or persistent helper was introduced.


Scope retired the second terminal failed run's node-local input archive, preserving the canonical packed corpus, entries, typed catalog, images and pushed failure receipts. The actual `results/live-scope/native2/corrected-direct-full/input-disk-retirement.json` receipt, written 2026-11-04T05:24:10.245024+00:00, records 5,196,251,136 allocated node bytes reclaimed, 0 PVC bytes, one link and no open references. This archive's allocated retirement is 4,096 bytes smaller than the earlier archive and is counted at its own observed size. Cumulative allocated node retirement becomes 11,378,544,640 bytes; cumulative allocated PVC retirement stays 77,125,124,096 bytes. This cleanup provides no replacement/restoration evidence; the next full transaction remains the owner's pending run.


The same published `2904af5c26` Native9 compiler-tools build resumed through the existing `hub_sources.build_all` API, existing cache and jobs=2 setting at 2026-11-04T05:42:05.402940Z after a fresh 18 GiB available-memory reading. It completed with return code zero at 05:54:06.351926Z in 720.948994 seconds. Actual cache statistics confirm that all nine completed outputs from the interrupted attempt were reused; the remaining tools, native backend and linker completed normally. The backend's final Ninja log contains 58 records. The earlier resource-interruption record remains unchanged. Raw status and actual commands are `results/live-scope/scoped-rung2-recorded/compiler-build-resume-status.json` and `compiler-resume/build/`.

The final compiler tree occupies 119,672 KiB, its cache 29,552 KiB and the retained published source snapshot 42,924 KiB of allocated space. These are final footprint readings, not peak storage or memory measurements. Peak memory remains unknown; sampled resource observations and final `oom_kill=5` are retained in `compiler-build-resume-resource-observations.jsonl` and `compiler-build-resume-final-resources.json`. The latter records 36,283,670,528 PVC bytes available at 05:57:58 UTC. This fresh lower capacity still requires a Source/preparation dependency assessment: the 1,336 retained Source7 rows are not a whole-rung peak estimate, and original `source.bc` remains a real provider/provenance input through pool binding. No Source, census, KVM run or live-replacement result followed this tools build.


Pool preparation no longer creates a whole-corpus `compiled.o` backup before replacing each `program.o`. Its existing call always supplies a pool namespace, so `bind_koperations.relocate` re-emits from the retained `load.bc`; it never reads the saved BPF object's bytes. Passing the current object path directly preserves that same IR-based binding and retry behavior without retaining the old object inode after atomic replacement. Existing legacy backups are left untouched, and no `load.bc`, original Source, optimizer/provenance input or packed transaction input is deleted. This changes only the existing Python preparation path; Native9's qualified compiler-source snapshot remains `2904af5c26`.

The shared constant-pool fixture now interrupts after actual backend/pool emission and before object publication, checks that both previous complete objects survive, then retries and checks byte-identical results with no new `compiled.o` backup. Its host execution passes in 44.423225 seconds. The existing AOT5 constant-pool KVM item passes in 36.363415 seconds using those retried inputs; actual export, link and native/JIT execution agree for all 256 inputs after compiler scratch retirement. Raw recipes, host fixture archive and statuses are `pool-no-backup-*` under `results/live-scope/scoped-rung2-recorded/provider-index-reuse/`. This removes an unnecessary unbound-object retention dependency; it does not establish a new full-cohort disk peak, reclaim legacy bytes automatically or supply an M4 replacement count.


The existing rung lifecycle now retires derived Source `program.o` files immediately after a successful Source stage, before census, whose actual inputs are retained Source and lowered LLVM. It keeps those IR inputs throughout packaging and pool binding. Only after the pool stage has a successful existing command/status receipt does the same `retire_build_outputs` API release derived Source-unit `source.bc` and prepared `load.bc`. Original Native modules, frontend/LTO optimizer inputs, compiler receipts and lowered facts remain retained. The existing retirement list accumulates completed releases across resumes. A failed or partial pool stage retains its IR for a real retry; a completed-cohort resume uses the existing same-command, return-code-zero receipts and skips the consumed stages. This does not alter the standalone pool module's requirement for retained IR when it is explicitly rerun.

The existing rung host item passes in 417.319073 seconds, including real `run_step` receipt handling for a failed first pool attempt, successful retry and a subsequent completed resume, plus its existing recursive-Make and actual frontend/LTO capture controls. The shared constant-pool fixture also uses the same retirement API after successful binding, then regenerates actual image/export plans without the retired IR. Its existing AOT5 KVM item passes in 92.952077 seconds: actual export, linking and all 256 native/JIT comparisons still succeed. Raw commands, statuses and guest output are `stage-retention-*` under `results/live-scope/scoped-rung2-recorded/provider-index-reuse/`. These controls prove the stage-consumer boundary; no full-cohort peak or M4 count is inferred.

Native9 remains on its already queued independent Source CLI and actual receipts, without adopting historical Native receipts or calling the whole-rung Native rebuild. After its real Source success, the caller can pass only `compiled/*/program.o` to the existing retirement API before census. After its real pool-stage success, the same API can release `compiled/*/source.bc` and `prepared/*/load.bc`; all original Native9 inputs and retained lowered facts remain. Packing still requires raw BPF objects for frame reading and exact-byte cache validation on resume, so those objects stay until complete packing closes that dependency. No Native9 Source or census job was started by this lifecycle change, and no legacy raw input was automatically removed.


The obsolete Source7 continuation was released after the coherent Native9 route was selected. Through the existing `retire_build_outputs` API, LIVE retired 24,300 generated files in its old `compiled` directory: 21,630 split `source.bc`, 1,335 `lowered.bc` and 1,335 `program.o`. The actual selection confirmed regular files with one link and unique unchanged inodes; a fresh check of 126 processes found no matching argv, maps or open descriptors. Every selected path was absent after retirement, with no external hardlinks. The final receipt records 8,872,562,688 allocated PVC bytes reclaimed (8,821,880,332 logical bytes) and 0 node bytes, finishing 2026-11-04T07:04:25.391734+00:00. Raw evidence is `results/live-scope/scoped-rung1/superseded-derived-unit-retirement.json` and its adjacent `superseded-derived-unit-selection.json`.

The actual `0_34` source/lowered/object witness remains in place, preserving the frozen helper's missing-owner evidence. Original Native images/config, all three original Source modules, available original capture inputs, frozen compiler/cache, metadata, partial journals, logs and incomplete-stage diagnostics remain retained. The current full Native2 transaction and Native9 inputs were untouched. The removed split files are products of the existing extractor over those preserved original modules and frozen reader; no old Source7 continuation is queued. Existing published gaps remain unknown rather than being upgraded by regeneration or retirement.

This explicit retirement adds 8,872,562,688 allocated PVC bytes to the prior 77,125,124,096, for 85,997,686,784 cumulative allocated PVC bytes retired. Cumulative allocated node retirement remains 11,378,544,640 bytes. These gross retirement figures do not promise a corresponding current free-space increase amid other writes, and add no M4 replacement/restoration evidence.


## Full AOT#5 transaction interrupted by the Workspace container exit

The third complete Native2/AOT#5 attempt started at 2026-11-04 05:26:38 UTC,
using all 21,236 prepared producer entries, the same 16 GiB runtime allocation,
shared file-backed QEMU RAM and the qualified direct-read block archive. The
matching untraced native oracle was already qualified. No replacement body,
input subset or compiler/verifier decision was substituted during this run.

The container exited at 08:13:28 before result export. The Pod recorded
`OOMKilled`, but the direct previous-agent log records a Tailscale watchdog
`UpdateStatus` call lasting 61.917 seconds, followed by fatal/reaper exit 1.
The last confirmed node OOM was the separate 07:23 `component_link-` event;
there is no new node OOM evidence establishing the cause of the 08:13 exit.
The actual container-status and previous-log evidence has one home:
`results/live-scope/native2/corrected-shared-full/aot-entry/container-exit-0813.json`.

PVC reconciliation at 08:21 found no `launch.rc`, transaction receipt, owner
stdout/stderr, fast-export status, wrapper return code or normal end marker;
`pytest.log` is empty. The old supervisor, pytest, timeout and QEMU processes
are absent. Their node-local input archive and unlinked RAM backing are gone;
the complete packed inputs, producer entries and typed catalog survive.
This is an interrupted execution, not a normal test failure or a compiler/JIT
refusal. Publication and restoration remain unknown, rather than zero, and
this attempt admits no live-replaceable measurement value.

The last actual resource sample, at 08:05:32, had 8,827,944,960 allocated bytes
in the 16 GiB logical RAM file and 5,196,242,944 allocated bytes in the input
archive. All inventoried workstream node storage totalled 14,040,858,624 bytes,
within the 15 GB budget; available memory was 19 GiB and the old cgroup OOM
counter was 6. The new container's counter is a different epoch. Automatic
scratch loss is credited as no cleanup. Typed reads saw the BPF ID allocation
cursor advance 13,490 to 18,955 to 25,421; those are cursor observations, not
loaded-entry, publication or restoration counts. The preserved 06:49:04 to
06:49:59 QMP pause followed an outdated growth sample; a fresh allocation
plateau led to resuming the same VM. No input device, backend or payload was
removed or modified.

Raw observations, configuration, launch script and reconciliation are under
`results/live-scope/native2/corrected-shared-full`. The next full retry needs
its reusable archive on the existing owning persistent path, preserving the
same format and reader, plus qualification of the existing-parser change.
The observed parse work and host CPU improvement do not establish overall
load-time attribution or solve the external container-exit dependency.

### Fresh kallsyms parsing on the real AOT5 image (2026-11-04)

The existing libbpf per-object symbol resolver now buffers physical lines
instead of performing a stdio conversion for every field. Every object still
reads the complete current namespace; no namespace or address survives object
load. Later duplicate/conflicting addresses, callback order and early return,
499-byte names, cross-line whitespace, malformed input and stream errors keep
the original decisions. This changes loader preparation only.

The exact production function passed differential comparison with the prior
function over 50,000 seeded byte inputs in four callback modes, explicit
boundary/conflict cases, open/read errors and all 56,246 records captured from
actual AOT5. Five alternating namespace parses used 19.8--20.5 ms CPU before
and 15.5--16.0 ms after; this is host parser CPU evidence, not attribution of
whole-image loading time. The existing empty-export KVM item passed in
44.93 seconds on the real AOT5 with 2 GiB: eight object load/close cycles
resolved `_stext` to the independently scanned address, executed both programs
with results 17/29 and scanned the complete namespace while JIT owners were
live and after close.

Raw source, namespace, differential output and KVM receipts are under
`results/live-scope/current-rungs/kallsyms-parser`. Caller setup failures are
retained separately: two incorrect exporter include recipes, a missing test
temporary parent, and binding assertions that assumed raw userspace or
queryable kernel instructions on this source-symbol kernel. The final control
uses the existing resolver callback plus actual program execution. Kernel
implementation commit: `effc0b6f76168b06fcbda646f12fb5cce11c66d2`.
No complete transaction, publication/rollback result or M4 number follows from
this parser control. The current user HOLD on full and >8 GiB guests remains.

The kernel code is committed locally, but two GitHub pushes returned server
`Internal Server Error` on 2026-11-04 at 09:59:22/09:59:59 UTC. The remote
branch still names `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`; the parent
gitlink remains there until the kernel commit has been pushed successfully.


## Retained memory by phase and compact runtime objects

The operator held complete transactions and guests above 8 GB until the current
rung 3 and rung 4 both have terminal A receipts in the existing function ledger,
or the maintainer confirms a second machine. This investigation starts from
the three interrupted complete Native2/AOT5 attempts; it launches no fourth full
transaction. The source observations and their classification are retained in
`results/live-scope/current-rungs/retained-memory-summary.json`.

| Phase / observation | QEMU RSS, KiB | Meaning |
|---|---:|---|
| Buffered: retained early observation, exact phase untagged | 5,458,924 | One sample; elapsed 4:54, no UTC stamp |
| Buffered: node OOM kill instant | 11,042,584 | Anonymous plus file RSS at termination, not a peak |
| Direct: retained input-read observations | 3,628,576 | Sample maximum at 04:40; ten retained RSS samples |
| Direct: node OOM kill instant | 4,088,840 | Anonymous plus file RSS at termination, not a peak |
| Shared file RAM: input-read growth | 4,722,748 | Sample maximum in this observed phase |
| Shared file RAM: post-input-read / loading | 4,883,968 | Sample maximum at 07:01: 26,560 anonymous and 4,857,408 file |
| Publication and restoration, all three attempts | unknown | No transaction completion receipt or phase memory peak |

True QEMU RSS peaks are unknown for all three attempts: neither a terminal
VmHWM nor per-command rusage survived. The kill instants and samples give lower
bounds only; a configured 16 GiB guest is not a QEMU RSS upper bound. The shared
run has an approximately 26-minute largest sampling gap and an unsampled final
eight minutes. Host page-cache and cgroup-byte peaks were not measured. Its last
8,827,944,960-byte RAM backing and 5,196,242,944-byte input archive are allocated
disk bytes, already included in the 14,040,858,624-byte lane total; they cannot
be added to RSS or counted again. The separate successful all-input preparation
reports a 1,319,016 KiB command peak in its existing
`native2-corrected-all-input-pack` receipt. These are different scopes.

The full prepared payload contains 4,936,687,563 bytes of compressed objects.
Staging retains those compressed files while kernel programs and BTF accumulate.
The existing loader already closes each libbpf object and releases its userspace
ELF data before loading the next, so retaining another userspace object was not
the remaining generic fix. Deleting persistent loader inputs would also change
the existing reusable-image contract. Instead, the existing packed-object
preparer now uses LLVM objcopy to remove DWARF from each runtime copy before
compression. Original compiler objects, Native DWARF, Source IR and external
source-copy metadata remain unchanged. Code/data, BTF, BTF.ext, symbols,
relocations and stack records remain available to the actual loader.

Thirty-two objects evenly spaced over the existing complete plan supplied this
transport-size diagnostic, without choosing compiler successes or extrapolating
a whole-cohort saving. Their original ELF total was 22,027,064 bytes. At the
existing gzip level 1 their packed total was 6,575,174 bytes; after stripping it
was 402,460 bytes from 1,899,568 ELF bytes. Every ordered allocated/BTF/stack
record and its link-order target survived, including repeated section names.
The original sample's gzip level 9 saved only about 10 percent while taking
14.184 seconds versus 1.079 seconds for level 1, so compression tuning was not
used as the repair. Raw measurements are `gzip-memory/default9.json` and
`gzip-memory/strip-debug.json` under the same results directory.

The existing host Source/census item passes in 39.461789 seconds and preserves
its source-copy ledger through packed preparation. Its command-tree maximum
RSS was 810,732 KiB. The existing three finite Native49 transaction controls
then pass in 26.885505 seconds with 2 GiB guests: successful publication and
restore, failed workload and restore, and a rejected publication with original
behavior retained. The controls also exercise completed-cache reuse, a truncated
packed file and migration of an old unstripped packed cache. The command-tree
maximum RSS was 123,408 KiB, not a measured full-image phase peak. Raw commands,
statuses and actual guest outputs are `gzip-memory/qualification/native49-modern`
and the preceding `qualification/focused/host-*` files.

The earlier finite failures remain recorded. An initial assertion collapsed
multiple `.stack_sizes` sections by name; the corrected check preserves their
order and associated sections. AOT5 successfully loaded the fixture and ran its
native probe but exposed only vmlinux BTF, so module-source lookup returned
ENOENT before any program load, for both packed and ordinary objects. A separate
old root loader did not support packed ELF or the current receipt fields. The
passing control uses the observed Native49 image/module pair and the modern
loader, rather than weakening either check. No kernel configuration was changed.

This removes avoidable runtime-payload bytes generically for packed objects; it
does not measure a reduced complete-transaction peak or add an M4 C-definition
count. Existing prepared bundles are unchanged until genuinely prepared again,
which still requires their original compiler input. The complete-image hold
remains in force.

With the shared PVC at 97 percent and only 14,629,392,384 bytes free, LIVE paused
only its own Native9 Source controller and extractor to prioritize rung 3/4.
Both are now stopped, all in-flight compiler children finished, and the original
supervisor, checkpoint/cache and inputs remain. The later 09:47 observation has
10,841,309,184 bytes free; Source is still incomplete, not a successful stage.
The actual identities and pause observations are `gzip-memory/source-resource-hold.json`.
No foreign process was signalled and no automatic scratch loss is credited as
cleanup. Cumulative explicit retirement remains 85,997,686,784 allocated PVC
bytes and 11,378,544,640 allocated node bytes; the supposed additional old load-IR
candidate was already retired, so its fresh contribution is zero.

Kernel publication completed after the retained server failures: a single
nonpersistent `git -c http.version=HTTP/1.1 push origin ebpfos/v7.1.8` succeeded
in 36.46 seconds, and a subsequent remote-ref read confirmed
`effc0b6f76168b06fcbda646f12fb5cce11c66d2`. No Git configuration, credential,
branch or force-push changed. This successful transport contrast does not
establish the earlier 500 root cause. The parent now pins that qualified
parser commit; the finite AOT5 control and full-transaction HOLD are unchanged.


## Finite transactions on the real AOT5 image

The next diagnostic keeps the real Native2/AOT5 image, loader and original
compiled payload. It uses the first 32 objects in the original complete plan
plus the existing live `hex_to_bin` observer, retaining every binding for those
objects. Selection does not inspect admission or publication outcomes. This is
a finite 33-object diagnostic, not a replacement for the held complete run.
The existing `test_source_live_replace` function check runs with 2 GiB guests;
its original BusyBox, virtio console/block and continuous observer remain.
The consumed configuration is retained as `finite-aot5.json`; exact original
config, selected producer records, membership and commands are under
`results/live-scope/current-rungs/finite-aot5-33/`.

| Existing function-check mode | Actual result | Outer seconds | Command-tree maximum RSS, KiB |
|---|---|---:|---:|
| AOT entry replacement | PASS: 33 loaded, 31 published and restored in one transaction | 21.130918 | 140,648 |
| AOT per-view selection | FAIL before publication: cgroup mountpoint unavailable | 8.608482 | 126,688 |

The entry receipt has 8 verified and 25 trusted programs, zero pipeline bugs,
and zero publication or restoration error. Its 31 linked entries are the same
31 restored entries. `do_collect` and `x86_wallclock_init` remain loaded but
unbound with the producer's existing `retired_init_text` reason: Linux has
already freed their native text. The continuing observer sees the selected
entry bytes during replacement and the original bytes after detach, with all
256 `hex_to_bin` results unchanged. BusyBox and virtio workload stdout/stderr
match before, during and after the transaction. This executes actual Linux
source bodies and their real image entry sites; no return-value substitute or
admission filter is introduced.

The same-input per-view attempt stops at `mkdir /sys/fs/cgroup` with EPERM,
before a selection rule or any version is published. The owning Native2
`kernel.config` explicitly disables `CONFIG_CGROUPS`,
`CONFIG_DEBUG_INFO_BTF_MODULES` and `CONFIG_EBPFOS_PTVIEW`; it uses the guess
unwinder rather than a reliable unwinder. The disabled PTVIEW backend and missing reliable-unwind support
also prevent repairing this artifact merely by choosing a task rule instead
of a cgroup attachment. The existing rule API does support task/context
selection; cgroups are only one selection mechanism in the design. No test
fallback, new selector gate or kernel configuration change was added.

The coherent Native9 input already enables cgroups, PTVIEW, reliable stack
traces and the ORC unwinder. Its original configuration and Native inputs stay
fixed, and its unfinished Source job remains paused for the current rung3/4
priority. Actual source paths and relevant configuration lines are retained in
`configuration-evidence.json` beside these finite results. The full-image and
large-guest hold remains unchanged.

The 31 figure is a finite physical entry-transaction result. It is not the M4
C-definition number: the complete image was not replaced, and Native2's
retained source-copy provenance still has the previously recorded missing
baseline optimization inputs. The generic compact-object preparation is
independently qualified above; this diagnostic deliberately retains the old
canonical packed bytes, so no full-payload memory reduction is inferred.


REVIEW-045's remaining kernel-reader cleanup is still an unqualified draft.
The existing writer and compiler reader already use the common entry table,
but the actual Native9 native.vmlinux has all three common-table symbols as
undefined weak symbols, with value and size zero, and no AOT-site symbols.
There is no Native9 AOT image or prepared transaction yet. A native-only
control would therefore exercise fallback behavior rather than the AOT
canonical-NOP table route; a module control would exercise the unchanged
module reader. No fabricated table, copied kernel pointer or new AOT demo
was used to claim coverage. The twenty-line header draft stays pending a
coherent real AOT table and the existing finite entry/rollback check after
the priority hold permits that preparation. Evidence is
`results/live-scope/current-rungs/review045-native9-feasibility.json`.


### 2026-11-04: pressure retirement and packed finite AOT5 transaction

The operator requested at least 15 GB of immediate LIVE retirement while rung 4
preparation writes to the PVC. LIVE terminated only its already stopped Source9
supervisor/controller/extractor (43447/43767/44798; all subsequently absent),
then removed `scoped-rung2-recorded` and `native2-holder-intake-20261103` in
full. The old `native2-live/image` now retains only the 33 finite-cohort objects,
their frame sidecars and original producer metadata. Unused full-image aliases
were removed. Current finite inputs are durable under
`/workspaces/LIVEAOT-inputs/native2-live/{finite-original,finite-packed}`;
the whole remaining `native2-live` occupies 3,973,120 allocated bytes.
Small configuration, partial Source journal and command records were retained;
the previous 632-row Source checkpoint is incomplete and cannot resume alone.

The retirement selected 274,070 regular files and released **19,195,543,552
allocated file bytes**, excluding external hardlinks and uncounted directory
blocks. During that interval volume free space increased from 9,123,753,984 to
28,435,324,928 bytes (**19,311,570,944 net bytes gained**). Concurrent workstream
activity means net free-space change is distinct from attributed file release.
After the finite run it was 27,597,660,160 bytes. This adds to the previous
85,997,686,784 PVC bytes for 105,193,230,336 cumulative explicit allocated file
bytes retired; node retirement remains 11,378,544,640 bytes. The exact receipt,
retained controls and dependency checks are under
`results/live-scope/current-rungs/storage-retirement-20261104/`.

The same first-32-original-objects-plus-hex observer cohort was passed through
`runtime.link.image.prepare(..., pack_objects=True)`, exercising the landed
DWARF removal on real input objects. The 33 gzip objects shrink from 475,820 to
43,853 bytes. Compiler frame sidecars compare equal. Original opaque
`functions.tsv` copy records are preserved with only object names renumbered;
the older pre-planner `entries.json` alone does not reproduce those records.
An initial setup assertion caught that distinction, and a second setup retry
attempted an existing symlink. Neither launched a guest; both were corrected
without changing production code or discarding producer evidence.

The existing `test_source_live_replace[aot-entry]` passes on the same real AOT5
image with a **2 GiB KVM guest**, BusyBox/virtio workloads and continuing hex
observer: 27.036819 seconds supervised (pytest 25.03 seconds), command-tree
maximum RSS 140,912 KiB. Its actual transaction receipt loads 8 verified and
25 trusted programs, publishes and restores 31 physical entries in one
transaction, with zero publication/restoration errors and pipeline bugs. The
two retired init entries remain unbound. All 256 hex results and workloads
agree before/during/after, including restoration of the original entry bytes.
This is a finite packing/publication result, not the full M4 C-definition
number or a measured reduction in full-transaction peak memory. Commands,
setup corrections, packed sizes and raw guest receipt are under
`results/live-scope/current-rungs/finite-aot5-33-packed/`.

For the retained packed finite case, the existing invocation is:

```sh
EBPFOS_LIVEAOT_INPUTS=/workspaces/LIVEAOT-inputs/native2-live/finite-packed \
EBPFOS_LIVEAOT_CONFIG=experiments/aot/liveaot/current-rungs/finite-aot5.json \
python3 -m pytest -q --guest \
  --guest-results=results/live-scope/current-rungs/finite-aot5-33-packed-next \
  'runtime/tests/test_aot_live_kvm.py::test_source_live_replace[aot-entry]'
```

The complete-transaction and >8 GiB guest hold remains in force. No new full
Source, census, Native/AOT build or complete guest was started for this work.

Rebuilding after the hold is lifted:

- Native2 retains `/workspaces/nums-inputs/build/repaired-native` (Native ELF,
  config and Source modules), `repaired-compiled` (manifest and lowered IR),
  the original repaired catalog and the existing codegen. Rebuild the existing
  census-unit, constant-names and native-functions tools; reconstruct the public
  namespace from Native BTF names minus the original private roles recorded in
  `results/live-aot-native2-holder-intake-20261103/private-role-causes.json`.
  Run a fresh `tools.aot.census` with that public namespace and
  `tools.aot.prepare_image_inputs` with the retained `bindings.csv`, then the
  existing catalog join and `runtime.link.image.prepare(..., pack_objects=True)`.
  The original argv/config records remain in the same results directory.
  Do not use deleted `--reuse-prepared` or `--providers` paths. Current-code
  regeneration need not reproduce the old intake byte for byte.
- Native9 requires a **new coherent capture**, not restoration of the deleted
  Native/three Source modules/1,130 paired optimizer inputs. The retained
  `configure.log` records tinyconfig plus `configs/busybox-minimal.config`,
  `configs/aot-minimal.config`, `configs/aot-network.config` and
  `experiments/aot/liveaot/scoped.config`. Existing entry points are
  `tools.aot.rung.configure` and `tools.aot.build.build(native_only=True,
  native_ir=...)`. The original complete capture argv was not retained;
  exact historical replay is not established. Save the new paired frontend/LTO
  observations and `link.json` together with the new Native output.
- Rebuild compiler tools through existing `hub_sources.snapshot` and
  `hub_sources.build_all`. Historical revision was
  `2904af5c26e27ac069385937cbd0c73cfc2c1842`; its kernel SDK was not frozen.
  Actual historical parameters remain in
  `results/live-scope/scoped-rung2-recorded/{compiler-build-queued-api,source-queued-command,catalog-queued-command}.json`.
  Run the existing `tools/compiler.py whole-kernel compile-source` with the new
  Native and all three new Source modules; do not use old success receipts to
  skip deleted outputs. The subsequent catalog must receive
  `--inline-inputs NEW/link.json` for that same capture. These instructions
  record how to regenerate; none of these jobs was started during the hold.


### 2026-11-04: finite transaction memory observations after compaction

The current ledger still has no terminal A receipt for corrected rung 3 or
rung 4. LIVE kept the complete-transaction and >8 GiB guest hold. The retained
full-run phase analysis remains `retained-memory-summary.json`: the shared-RAM
attempt's largest observed QEMU RSS is 4,883,968 KiB in the inferred post-read/
load interval, but its true peak and publication boundary remain unknown.
The longest retained sample gap is about 26 minutes, with the final eight
minutes unsampled. No exact full-image peak can be recovered from these data.

Using the same durable original and compact 33-object inputs on actual AOT5,
LIVE ran the existing `test_source_live_replace[aot-entry]` twice, sequentially,
with 2 GiB KVM guests. A disposable diagnostic pytest plugin adds BusyBox
`time -v` around the unchanged loader command and meminfo snapshots before
loading, during the published workload and after rollback. The existing test
still checks all 256 hex outputs, continuing-worker entry bytes, restored
bytes, transaction receipts and BusyBox/virtio outputs. No production code,
loader tier rule, input membership or kernel configuration changed.

| Observation (KiB) | Original payload | Compact payload |
|---|---:|---:|
| Loader command terminal maximum RSS | 30,240 | 28,208 |
| Guest MemAvailable before load | 2,007,760 | 2,007,008 |
| Guest MemAvailable during published workload | 1,982,300 | 1,988,448 |
| Guest MemAvailable after rollback | 1,985,912 | 1,986,712 |
| Sampled QEMU RSS maximum | 152,624 | 147,088 |

Both receipts load 8 verified and 25 trusted programs, publish and restore
31 physical entries in one transaction, and report zero publication and
restoration errors or pipeline bugs. The two retired-init loads remain
unbound. Supervised elapsed times are 15.718966 and 19.294925 seconds
(pytest 12.31 and 18.90 seconds). There is no timing improvement claim.

This single original-then-compact pair is a bounded qualification of the
existing generic packed-object reduction, not a performance estimate or
projection to the complete image. BusyBox's terminal wait4 RSS describes the
loader command and descendants, not total simultaneous guest memory. Guest
meminfo values are boundary snapshots rather than phase peaks. Sampled QEMU
RSS/high-water fields remain lower bounds on its full lifetime; they are not
added to guest figures or host command-tree rusage. Post-rollback snapshots
include asynchronous reclamation and the continuing observer. These checks
reveal no new finite publication/restoration failure; the full M4 C-definition
number remains unknown.

Raw exact commands, diagnostic plugin, guest receipts, boundary memory,
terminal timing and 48/55 QEMU samples are under
`results/live-scope/current-rungs/finite-packed-memory/`. Both jobs are terminal.
LIVE removed six older completed scratch directories only after active-reference
and durable-input checks, reclaiming 16,244,736 allocated regular-file bytes.
The completed diagnostic scratch then released another 16,384 bytes: total
**16,261,120 node bytes this turn, 0 PVC bytes**. Retained durable finite inputs
were preserved; no foreign scratch was removed.


### 2026-11-04: finite real-AOT workload failure and ABI publication refusal

The corrected rung3 and rung4 A receipts remain pending, so LIVE kept the
whole-image/>8 GiB guest hold. Two sequential **2 GiB AOT5** controls reuse the
durable compact 33-object Linux-source cohort, existing fixture/loader and
BusyBox/virtio workloads. No compiler, loader, kernel or admission code changed.
These are deliberate negative proposals, not newly discovered failures of the
unchanged input or causes assigned to unmeasured full-image definitions.

| Control | Actual loads | Publication/restoration | Result |
|---|---|---|---|
| Workload exits 7 after real published workloads | 8 verified, 25 trusted | 31 published, 31 restored | Original exit 7 retained; publication/restoration errors 0 |
| Propose `hex_to_bin` for zero-argument `schedule` | 7 verified, 26 trusted | 0 published, 0 restored | Kernel publication error -91 (`EPROTOTYPE`); workload not run |

The workload control uses the existing `test_source_live_replace[aot-entry]`
through a disposable diagnostic plugin. It appends `exit 7` to the already
published workload and captures/validates that owner status before allowing
the controller to finish its original checks. The existing 256-input hex
checks, continuing-worker changed/original entry observations and all
before/during/after workload comparisons pass. Its receipt independently
reports returncode 7 and all 31 entries restored. Supervised test elapsed is
11.333642 seconds (pytest 11.03 seconds), with zero pipeline bugs.

The publication control changes only the proposed target for the existing
`hex_to_bin` program to actual Linux `schedule`; the other input rows, compiled
program bytes and producer records remain. Every program reaches the verifier/
trusted loader and JIT. The target resolves successfully before the real kernel
link rejects its incompatible ABI with `EPROTOTYPE`. Its receipt says
publication_attempted=true, publication_error=-91, restoration_error=0 and
pipeline_bugs=0; bound copies carry published=false/restored=false. No during
workload file exists. The continuing hex observer retains its original bytes
and all 256 native outputs across 175 records before/after; BusyBox/virtio
outputs still match. This observer covers one real entry, not an independent
byte snapshot of every other proposed target; zero publication is reported
from the actual kernel-link receipt, without claiming that stronger byte proof.

Both guests completed. The first host parse of the negative observer stream
omitted explicit binary mode on a nested `gzip.GzipFile`; that assertion failed
after guest completion. Correcting the reader validated the same retained
output offline, with no guest rerun. Publication guest elapsed time was not
retained before this parse error and remains unknown rather than reconstructed
from file timestamps. Exact launch, mutation/inputs, plugin, status and raw
guest receipts remain in `results/live-scope/current-rungs/finite-aot5-failures/`.

After both terminal controls and validation, LIVE retired only its completed
`/var/tmp/live-finite-failures-*` directory, reclaiming **851,968 allocated
regular-file node bytes; 0 PVC bytes**. Durable input dependencies and foreign
scratch were preserved. These controls add failure-path evidence for the
existing transaction; the full-image M4 C-definition count and peak memory
remain unknown, and no complete transaction was started.


### 2026-11-04: finite AOT owner exit after publication

The current corrected rung3/rung4 A receipts are still absent. Under the same
whole-image hold, LIVE ran one **2 GiB AOT5** guest using the durable compact
33-object source cohort and existing fixture/loader. After the already-published
BusyBox/virtio workloads finish, the workload reads its actual PPid and verifies
that process's comm is `image-link`, then sends SIGKILL only to that guest owner.
The controller checks owner status 137 and waits for the surviving workload's
completion marker before taking restoration observations. No host or foreign
process was signalled, and no production or kernel code changed.

The guest completes in 7.963432 seconds. Live loader stdout records 33 loads
(8 verified, 25 trusted) and `linked 31` before the signal. The continuing hex
observer spans 251 records: it sees the changed entry while publication is live
and the original entry after owner exit. All 256 outputs and all BusyBox/virtio
stdout/stderr agree before/during/after. The original entry bytes are restored
in the after snapshot. Before/during phase sets also contain boundary-overlap
observations because phase-marker writes follow publication or owner exit;
those marker windows are not kernel atomicity measurements.

The terminated loader does not print its explicit `restored` line and does not
produce `transaction.json`. Thus the receipt-based restored-entry count is
**unknown**, not 31 and not a negative result. The independently observed hex
entry restoration is evidence for link-FD cleanup after owner process death;
it is not a full independent byte check of all 31 sites. This is also distinct
from killing the guest or Workspace container, where the running Linux image
itself is lost. No M4 C-definition count is inferred or measured here.

Raw exact controller, inputs, owner identity/status, live stdout, observer
stream, workload outputs and terminal status remain under
`results/live-scope/current-rungs/finite-aot5-owner-exit/`. This adds a finite
owner-exit check to the earlier successful explicit-detach, failed-workload
and ABI-refusal evidence. After terminal validation, LIVE retired only its
completed `/var/tmp/live-owner-exit-*` scratch: **4,096 allocated regular-file
node bytes reclaimed; 0 PVC bytes**. Durable finite inputs and foreign scratch
remain. No complete transaction or >8 GiB guest was launched.


### 2026-11-04: finite overlapping-owner publication conflict

Corrected rung3/rung4 terminal A receipts remain absent; the whole-image and
>8 GiB guest hold stayed in force. One **2 GiB AOT5** guest reuses the same
compact 33-object Linux-source cohort, current fixture/loader and original
BusyBox/virtio workloads. While the first owner holds its actual publication,
its workload starts a second existing `image-link` over the identical plan.
No program or target is filtered before the compiler/verifier/JIT; no new
product lock, gate, owner wrapper or kernel code is added. A disposable
pytest diagnostic plugin inserts this nested command into the existing
`test_source_live_replace[aot-entry]` workload.

Both owners load all 33 programs (8 verified, 25 trusted each). The contender
reaches actual kernel publication, which returns **-16 (`EBUSY`)**. Its receipt
records publication_attempted=true, zero linked/restored entries, no restoration
error and zero pipeline bugs; bound-copy publication flags are false. Its
proposed workload never runs. Snapshots of the active hex entry immediately
before and after contender cleanup equal the first owner's published entry.
This proves preservation of that independently observed entry, not a separate
byte snapshot of every target.

The first owner's existing continuous observer and all 256-result/workload
checks pass. Its own terminal receipt records **31 entries published and
31 restored in one transaction**, publication/restoration errors 0 and pipeline
bugs 0. The two retired-init programs remain unbound. Supervised elapsed is
19.210777 seconds (pytest 18.81 seconds). This is a finite physical transaction
and conflicting-owner failure check, not 66 distinct running definitions or
the complete M4 C-definition result. No six-number measurement was invoked.

Exact diagnostic plugin, command, unchanged inputs, both live-owner receipts,
entry snapshots, worker stream and terminal status remain under
`results/live-scope/current-rungs/finite-aot5-owner-conflict/`. The check found
no new blocker in this finite overlap path. After terminal validation, LIVE
removed only its own completed `/var/tmp/live-owner-conflict-*` scratch,
reclaiming **12,288 allocated regular-file node bytes; 0 PVC bytes**. Durable
finite inputs and foreign scratch were preserved; no full transaction started.


### 2026-11-04: finite reacquisition after rejected-owner cleanup

With corrected rung3/rung4 A still pending, LIVE kept the complete-transaction/
>8 GiB guest hold and ran one **2 GiB AOT5** guest using the same durable compact
33-object source cohort. The existing finite overlap diagnostic was extended
only in a disposable pytest plugin: after the first owner detaches, a fresh
existing `image-link` immediately loads and publishes the same plan. A fresh
continuing-worker handshake distinguishes retry observation from an old marker.
No compiler, loader, kernel, configuration or admission code changed.

All three attempts reach the verifier/trusted loader and JIT, loading 8 verified
and 25 trusted programs each. The contender is rejected by kernel publication
with `EBUSY` (-16), with zero publication/restoration and no workload execution.
The first and subsequent owners each have their own terminal receipt showing
**31 published and 31 restored entries**, returncode 0, zero publication and
restoration errors and zero pipeline bugs. The subsequent successful receipt
rules out a stale ownership reservation blocking this finite retry. These are
two separate transactions over the same physical entries, not 62 distinct
running definitions or a complete M4 count.

Independent retry snapshots show the hex entry patched during reacquisition
and original before and after; the continuing observer sees the reacquired
version and retains all 256 correct results across 736 records. Its stream
also spans the first owner and conflict cleanup. Original and reacquired
BusyBox/virtio stdout/stderr agree. The existing first transaction function
check remains intact and passes. Supervised elapsed is 21.118441 seconds
(pytest 20.86 seconds). No new blocker is observed in this finite lifecycle.

Exact diagnostic plugin/command, unchanged input paths, all three actual
receipts, observer stream and snapshots remain under
`results/live-scope/current-rungs/finite-aot5-reacquire/`. After terminal guest
and receipt validation, LIVE retired its own completed `/var/tmp/live-reacquire-*`
scratch: **12,288 allocated regular-file node bytes; 0 PVC bytes**. Durable
inputs and foreign scratch remain. Full-image peak memory and the C-definition
M4 count remain unknown; the real common-table reader qualification still
needs coherent AOT preparation, and per-view selection on this Native2/AOT5
artifact still faces its compiled-out PTVIEW/cgroup configuration described above.


### 2026-11-04: release frame inputs after each object's final load attempt

The loader retained compiler frame names/tables and per-entry trusted
stack-size arrays until complete transaction teardown, although only the
synchronous libbpf load callbacks consume them. In the retained post-input/
loading phase, those live allocations therefore accumulated across objects.
`runtime/link/image_link.c::load_object` now releases them at its unified exit,
after every verified, diagnostic and trusted retry has completed. Early read,
frame and allocation failures use the same exit. Pointers/counts are cleared;
main's duplicate teardown frees are removed. The shared AOT exporter can
still safely free its now-null size pointers. Program FDs, BTF/JIT objects,
rejection/verification logs, placement and transaction receipts remain valid.
No call-path code, tier decision, quota, API or configuration is added.

The existing trusted-source KVM check now asserts that load-only storage has
been released while its actual trusted JIT program remains accessible. The
old loader reproduces the new assertion failure in a real **1 GiB AOT5** guest
(check exit 134); the patched loader passes. Before this red baseline, the
fixture's C caller failed to link its existing operations-map API. Its build
now links the existing `entry_bpf.c` companion, and the absent-native case no
longer requires an exporter it never invokes. These changes add no test cases
or substitute program behavior.

| Validation | Terminal outcome | Supervised seconds |
|---|---|---:|
| Existing trusted-source/frame lifetime KVM check | pass | 9.708158 |
| Existing real 33-program AOT5 entry transaction, 2 GiB | pass: 31 published and 31 restored; errors/pipeline bugs 0 | 19.287791 |
| Existing three tier transaction KVM outcomes, 2 GiB each | all pass: success, failed workload, failed publication/binding | 26.022479 |
| Existing current-source AOT packager host check | pass | 352.830355 |

The host interval includes rebuilding current compiler dependencies; pytest's
reported test interval is 29.28 seconds. The host check verifies packaging
metadata, not C-pointer lifetime; the new KVM assertion provides that evidence.
The real transaction still loads 8 verified and 25 trusted programs and checks
all 256 hex outputs, continuing-worker entry changes/restoration and original
BusyBox/virtio outputs. Its finite physical result is not the full M4 count.

Independent `/root/aot_entry` lifetime review passes: no post-load consumer or
pre-load allocation requires the removed main frees, and cleared pointers keep
the include-based exporter cleanup safe. Production code changes are 13 added/
6 removed lines (net 7); the existing test changes are 4 added/2 removed lines.
There is one additional entry scan per object, within the loader's existing
O(objects * entries) bookkeeping class; no CPU improvement is claimed. This
reduces cross-object live scratch, but allocator retention and the full cohort's
RSS peak have not been measured. The earlier memory pair belongs to its earlier
loader and is not relabelled as a measurement of this patch.

Exact build command, red/green guest output, current finite receipt, focused
host/KVM statuses and review are under
`results/live-scope/current-rungs/load-frame-lifetime/`. The tested loader is
retained at `/workspaces/LIVEAOT-inputs/native2-live/image-link`, with both
finite input cohorts pointing to it. It occupies 2,514,944 allocated PVC bytes.
After all jobs completed, LIVE retired its three own baseline/candidate scratch
roots: **8,024,064 allocated regular-file node bytes reclaimed; 0 PVC bytes**.
Shared toolchain cache and foreign scratch remain. Corrected rung3/rung4 A
receipts remain pending, so no complete transaction or >8 GiB guest was started.


### 2026-11-04: remaining obsolete Source7/build derivatives and reader inputs

With corrected rung3/rung4 A still pending and PVC free space falling below
16 GB, LIVE retired 53,133 unused regular-file derivatives: obsolete Source7
compiled/compiler/tool/cache outputs, and Kbuild `.o`/`.a` files outside the
protected helper/SDK directories. Actual active FD/maps checks found no reader
of the selected files. Source7 Native image/object/BTF, all original Source
modules, config and the exact `compiled/0_34/{source.bc,lowered.bc,program.o}`
witness remain. SDK headers, configuration, Module.symvers, runnable helpers,
frontend BC/YAML/command records, all current boot images and both durable
33-object finite input cohorts remain. No foreign directory was selected.

The retirement releases **953,262,080 allocated regular-file PVC bytes**.
A lossless archive of 239 Source7 audit/source/config records occupies 2,449,408
allocated PVC bytes. Released file blocks minus that archive are 950,812,672
bytes, before small receipt costs and concurrent writes; actual volume free
space rose from 13,370,298,368 to 13,985,947,648 bytes (**615,649,280 bytes**).
These are distinct observations, not all attributed to LIVE. The completed
node archive scratch released another **2,453,504 allocated file bytes** and
was removed. The exact inode/link accounting and selection are in
`results/live-scope/current-rungs/superseded-source7-build-retirement/receipt.json`.

Two existing Source7 `cohort-resume`/`scoped-configuration` configs remain as
historical replay recipes; neither has a current ledger owner or tracked
script caller. The legacy four-site `liveaot/config.json` also names the now
retired `build/lib/hexdump.o`. Their reports now explicitly mark these
superseded recipes. No current finite recipe names a removed object; both
finite cohorts' loader/fixture/plan/object/frame dependencies pass read checks.
Configuration parameters and recorded historical results were not rewritten.

For a later Source7 diagnostic, restore its records with
`tar -xzf results/live-scope/current-rungs/superseded-source7-build-retirement/source7-records.tar.gz -C /workspaces/LIVEAOT-inputs/scoped-rung1`.
That archive restores records/source, not compiled binaries or all derivatives.
Rebuild the existing compiler tools from the recorded revision/SDK through
`hub_sources.snapshot`/`hub_sources.build_all`, then regenerate Source products
from the preserved Native and `source-modules.json` through the existing
`tools/compiler.py whole-kernel compile-source` path. The retained rung rebuild
recipes describe the owning stages; deleted outputs must be regenerated rather
than skipped using historical success receipts. Kbuild products are rebuilt
through the existing kernel build and retained `.config`/`.cmd` dependencies
(the legacy object target is `lib/hexdump.o`). Changed source/SDK requires a new
coherent capture and validation, not pairing regenerated files with an old
AOT receipt. None of these rebuilds was started during the priority hold.

A separate read-only check sharpened REVIEW-045's remaining qualification:
`single-entry-table/aot.vmlinux` has the real common entry table, whereas
canonical AOT51 `/workspaces/VERIFIER-inputs/rung1-current/aot-inputs/aot.vmlinux`
has only the old AOT-specific table and undefined weak common globals. Actual
symbol output is retained in `entry-table-qualification-inputs.json`. Independent
inspection also decoded the table records. Neither examined image contains
the pending `function_entry_slots.h` draft, so the common-only reader cannot
be qualified by silently pairing it with canonical old-table-only AOT51.
The prior AOT5 finite runs remain evidence for their actual deployed reader;
the draft stays uncommitted pending a coherent new AOT product. No compatibility
shim, fabricated table, new build or guest was introduced. Full M4 and true
full-transaction peak memory remain unknown.


### Mapped source-scope records (2026-11-04)

The retained full-image timelines still establish input-reading/file-backed
residency as the largest sampled phase (4,883,968 KiB QEMU RSS); their sampling
gaps and missing terminal byte peaks prevent a true full-transaction peak.
The earlier runtime-ELF compaction remains in place. This step removes another
copy during metadata intake: the existing transaction receipt reader maps the
staged immutable `functions.tsv` read-only, scans row boundaries, and copies
only the short binding prefix for its existing parser. JSON suffixes reference
the same ramfs file pages until receipt writing finishes. There is no new
loader mode, helper, eligibility filter or ordinary-call-path behavior.

The unchanged 33-object real Native2/AOT5 cohort has 47 metadata rows and a
524,019-byte sidecar. The reader eliminates 521,566 bytes of persistent scope
string payload (plus terminators), while each member gains one size field;
it also avoids a maximum 272,643-byte row copy. A baseline rebuilt against the
same current libbpf and the final candidate both load 8 verified/25 trusted
programs and publish/restore 31 entries in one transaction, with zero pipeline,
publication or restoration errors. Every source-scope record agrees. At the
actual during-workload sample, anonymous RSS is 5,616 versus 5,100 KiB; file
RSS is 1,656 versus 2,168 KiB, and total RSS is 7,272 versus 7,268 KiB. The new
read-only mapping references pages already held by guest ramfs. These are
single-pair snapshots, not peak or whole-image savings. Elapsed times are
13.070523 versus 49.342477 seconds on the shared host, not a speedup claim.
An intermediate mmap-plus-getline candidate increased anonymous RSS and was
replaced by the mapped-row parser; its raw results remain, not as acceptance.

The existing three real Native49 KVM outcomes pass in 41.101978 seconds,
including actual publication refusal and rollback after workload failure.
They now also preserve nested/escaped Unicode scope records across CRLF rows
and EOF without a final newline. Nine temporary host differential cases
(including absent/empty metadata, empty scope, legacy four-field rows and
malformed/unknown bindings) match the old reader byte-for-byte. Independent
read-only review passes; production net growth is 35 lines and the existing
KVM test grows by 9, with no new test cases. Raw commands, receipts, maps,
status snapshots and comparison are in
`results/live-scope/current-rungs/mapped-scope-records/`.

All jobs are terminal and own scratch was removed: 9846784 allocated
regular-file bytes reclaimed from `/var/tmp`, zero PVC file bytes reclaimed.
The tested loader replaces the existing durable finite loader; the current
finite input sets are unchanged. Corrected rung3 remains maintainer-paused
and rung4 A remains pending, so no complete transaction or guest above 8 GiB
was started. These 31 physical entries do not establish the M4 C-definition
count: paired original all-copy evidence and the coherent full transaction
remain required. The common-only kernel entry-reader draft remains uncommitted
pending coherent new-AOT qualification.


### Compact supplied-plan inputs, not only fresh plans (2026-11-04)

The live check reused an existing `image.tsv` verbatim and therefore bypassed
`prepare(..., pack_objects=True)`. Its supplied original ELF inputs still
occupied ramfs after extraction. The existing compactor now has one shared
`pack_object` implementation, used by both fresh preparation and supplied-plan
transport. It accepts original or gzip input. Fresh prepared plans avoid a
second pass. Supplied plan names, target/binding rows, frame records and opaque
source/authority sidecars are unchanged. No CLI mode, eligibility filter or
ordinary-call-path work was added. This fixes the path missed by the earlier
compaction; the retained memory timelines still give sampled lower bounds,
not the true full-transaction peak.

A complete host-only pass used every object named by the retained Native2
producer plan `/workspaces/nums-inputs/build/repaired-prepared/image.tsv`:
21,236/21,236 inputs, 5,111,983,736 original ELF bytes, 240,101,600 stripped ELF
bytes and 91,020,969 gzip transport bytes (98.219459% less object payload).
It completed in 2452.488297 seconds. Terminal process high-water marks are
27,792 KiB for Python and 57,796 KiB for the largest child; these are separate
process RSS values, not a simultaneous process-tree/cgroup peak. Every object
was processed; no compiler, verifier or JIT verdict was selected or reclassified.
This is an exact object-payload measurement, not a new complete guest result,
archive-size projection, proof of memory fit or M4 C-definition count.

Real AOT5/2-GiB checks pass for both supplied original and already-packed
33-object plans (22.972652 and 24.916679 seconds). Original object transport
shrinks from 475,820 to 43,853 bytes; the already-packed payload remains
43,853 bytes. Both load 8 verified/25 trusted programs and publish/restore
31 entries in one transaction with zero pipeline/publication/restoration
errors. The diagnostic hook also checks unchanged plan/opaque-sidecar bytes.
The existing three Native49 verifier-first KVM outcomes pass in 26.666022
seconds, including publication refusal, failed-workload rollback and the
existing cache/ELF-section preservation assertions. No test item was added.
Independent read-only review passes; net code growth is 15 production lines
and 10 lines in the existing live KVM check.

The next finite cohort takes the first 256 objects in the original producer
order plus the mandatory original source observer, preserving every row per
selected object and the opaque sidecar records. Actual AOT5 KVM exits 1 after
119.735417 seconds: 190 programs load (14 verified/176 trusted), then
`object-66.o`, `bpf_entry_text_location`, fails before publication. libbpf
reports `ebpfos_native_entry_functions` at both 0xffffffff81bcc090 and
0xffffffffa0203030. The core image and observer module legitimately define
same-named per-image entry metadata. The aggregate 67 pipeline-bug entries
include one failed object and 66 unattempted objects after the abort; they
are not 67 independent compiler failures. Diagnostic published/restored zeros
are not a whole-image live-replaceable count.

Read-only diagnosis identifies the all-namespace userspace scan preceding the
existing `BPF_BTF_SOURCE` relocation path. These synthetic globals have no
BTF VAR records in AOT5, so typed VAR lookup alone is insufficient. The next
repair must preserve source/weak-symbol capability behavior and use the
existing verifier/JIT authority. Source scalar declarations currently lack
provider-module identity; module-shadowing ownership is not qualified by this
core-plus-fixture failure. No symbol renaming, fixture removal, function skip
or first-match exception was introduced. Details: `next-blocker-review.json`.

All jobs are terminal. Own scratch was removed, reclaiming 139,759,616 allocated
regular-file node bytes; PVC file bytes reclaimed 0. Original source inputs and
durable finite controls remain. Raw recipes, exact byte records, KVM receipts,
cleanup and rebuild directions are under
`results/live-scope/current-rungs/retained-plan-transport/`. The final A-ledger
observation still has corrected rung 3 externally stopped/pending and rung 4 pending;
no complete transaction or guest above 8 GiB was started. Full M4 and the true
full-transaction peak remain unknown. The common-only kernel entry-reader
draft still requires a coherent new AOT qualification product.


### Let supported source operands reach kernel symbol resolution (2026-11-04)

The unchanged first-256-object producer cohort plus the original source
observer reproduces the entry-table name collision in real AOT5/2-GiB KVM.
The previous loader stops on `object-66.o` (`bpf_entry_text_location`) after
190 loads (14 verified/176 trusted), before publication: the flat userspace
namespace rejects core and observer-module addresses for the same name.
The fresh baseline takes 37.511724 seconds; it reproduces the retained failure.

The existing libbpf extern resolver now records whether the kernel supports
resolving each address-only source operand, using the existing scalar or
weak-symbol capability as appropriate. Such operands bypass the preliminary
flat scan and unresolved-userspace check and retain their BTF name/weak role
through the existing `BPF_BTF_SOURCE` relocation. The existing verifier/JIT
lookup decides them. Typed imports, unsupported source operands and the
resolved-weak/scalar-only fallback retain their previous paths. No symbol-name
exception, renamed metadata, provider guess, eligibility gate, duplicate
resolver or ordinary-call-path work was added. The private flag does not
pretend that userspace already found the address.

With only this loader repair, the same real cohort loads all 257 programs
(25 verified/232 trusted) in 59.029316 seconds with zero pipeline bugs. It then
stops at binding `entry_prepare`: `ENOENT`, before publication. These zeros
are a finite pre-publication diagnostic, not a whole-image live count. The
next repair must establish that target through the existing binding mechanism;
this step does not classify the cause of its missing target. No failed row
was skipped to produce a passing transaction.

The unchanged real 33-object AOT5 control passes in 13.223979 seconds,
publishing and restoring 31 physical entries in one transaction, with zero
pipeline/publication/restoration errors. Original `hex_to_bin` output over
256 inputs, its continuing worker and BusyBox/virtio workloads match across
phases. The existing three Native49 tier outcomes pass in 36.555183 seconds,
including failed-workload rollback and actual kernel publication refusal.
Their source now checks a strong present, weak present and weak absent
address-only import, preserving the existing arithmetic oracle. The existing
namespace-reader/empty-export check explicitly exercises its older-kernel
weak-symbol path via the existing feature-cache test API; fresh scans while
JIT programs are live and after close pass on Native49 and Native2
(26.962854/27.048091 seconds). No test item was added. Initial diagnostic runs
with a missing kernel-image argument and a misspelled fixture symbol are
retained separately; the final corrected commands pass.

A temporary host harness calls the actual extern resolver for all 16
capability/weakness/presence combinations using the existing feature cache;
all pass. This checks dispatch and fallback, not kernel execution. Independent
read-only review passes for production and existing-test changes. Source
scalar operands still carry no provider-module identity: this repair does not
qualify module-only duplicate or module-shadowed ownership. Older kernels can
still diagnose ambiguous weak names through their retained fallback.

All jobs are terminal. Own scratch was deleted after checking that no process
held it: 37,707,776 allocated regular-file node bytes reclaimed; PVC file bytes
reclaimed 0. The tested loader atomically replaces the existing durable finite
loader; original/queued inputs and all foreign scratch are preserved. Raw
commands, before/after receipts, host controls, review, cleanup and rebuild
directions are in `results/live-scope/current-rungs/source-symbol-authority/`.
Corrected A3/A4 remain pending; no complete transaction or guest above 8 GiB
was started. The full M4 C-definition count and true complete-transaction peak
remain unknown. The common-only kernel entry-reader draft stays uncommitted.


### Preserve the physical callable description of retained AOT bodies (2026-11-04)

The 257-object replay's next `entry_prepare` binding failure is not a missing
native text symbol. Native2 has that local function at 0xffffffff813a0190;
AOT5 has it at 0xffffffff814da880. Both execution BTFs omit its FUNC record.
Native DWARF marks it `DW_CC_nocall`: `task` is constant zero and the four
physical formals are entries/count/source/owner, with owner in RCX. The
retained LLVM body likewise has four arguments. Its BPF BTF, however, still
advertised the five-formal source prototype. Copying that proposed source
record into native BTF, or guessing an address, would not establish the native
callable identity. Current shared planner private/holder roles remain the
route for closing these bodies through their real callers.

This investigation exposed a separate retained-input packaging defect. AOT
packaging now reuses the existing `normalizePrivateParameters` projector on
all compiled definitions, including roots promoted by extraction. It keeps
the source value ABI and constant-formal evidence while describing the actual
physical inputs. The projector also recognizes its producer's existing
canonical BPF address-result encoding: an integral AS0 64-bit LLVM pointer
with the exact unsigned64 scalar address-result debug type. It preserves that
scalar result and grants no pointer authority. The creator and reader now
share that encoding's one production spelling. No new ABI implementation,
wrapper, function filter, target guess or ordinary-call instruction was added.

The first five-line caller change passed an integer-result host control but
failed this actual pointer-result input: both BTFs still had five parameters.
Its raw receipts remain in `first-candidate/`. The completed repair gives
physical BTF arity 5 -> 4 on the actual retained Linux body. `llvm-diff`
reports unchanged LLVM operations/calls, and all 2624 executable BPF bytes
match between the baseline and repaired packages. Both retain the logical
five-formal signature and the exact constant-formal mapping
`live0/live1/live2/constant(i8,0)/live3`. The result stays scalar; no native
BTF was created or changed. Small original/repaired BPF objects are retained
losslessly compressed beside the command/status records.

Real AOT5 KVM uses the same 257-object producer-order cohort, original target
rows, frame records and opaque sidecars. Only the causal object's package is
regenerated through the shared compiler. It loads all 257 programs
(25 verified/232 trusted), with zero pipeline bugs, then returns `ENOENT`
while binding `entry_prepare`, before publication (88.861707 seconds). This
qualifies the corrected BPF type's real load, not replacement of that private
native definition. No missing target was skipped. The unchanged 33-object
AOT5 control passes in 18.091000 seconds: 31 physical entries published and
restored in one transaction, errors zero, with original source output and
continuing BusyBox/virtio workloads preserved.

The existing host packaging check is extended with a pruned formal plus this
canonical pointer-result state. It checks physical arity, retained logical
and constant metadata, and unchanged body/call operands with `llvm-diff`;
no test item is added. The initial standard invocation passes (38.80 seconds
pytest, 467.508268 seconds including cold shared-tool setup); the strengthened
final focused invocation passes in 0.894149 seconds outer/0.63 pytest after
build reuse. Existing 26 constant-formal controls pass in 11.367929 seconds
including their build. These timings are validation receipts, not performance
claims. An attempted `--guest` host invocation deselected its item (exit5),
so the final host-only command uses pytest's existing `confcutdir` option;
it is not a KVM receipt. Independent read-only review passes. Foreign test
cleanup hunks were excluded from the owned commit patch.

All finite jobs are terminal. Own scratch was removed after checking no
process held it: 88,305,664 allocated regular-file node bytes reclaimed;
PVC file bytes reclaimed 0. Original and queued inputs, durable controls and
all foreign scratch remain. Raw diagnosis, actual native DWARF, BTF records,
matched packages, KVM receipts, review and rebuild directions are under
`results/live-scope/current-rungs/entry-binding/`. The next work is a coherent
finite holder/publication plan using the existing native-role authority;
standalone native binding remains unresolved. No complete transaction or
guest above 8 GiB was started. Full M4 C-definition coverage and the true
complete-transaction peak remain unknown; the common-only kernel entry-reader
draft is still uncommitted.


### Stage the real prepared plan and expose the rollback blocker (2026-11-04)

The existing live check could not consume a real census output directory:
it staged every child beside `image.tsv` as a file. The same 257-root input
fails before guest launch with `IsADirectoryError` on compilation directory
`0_10086` (8.126043 seconds). Host compiler inputs, directories, markers and
logs are not runtime dependencies. The check now stages every object named
by the plan, existing referenced frame files, the plan itself and the loader's
opaque functions/operations/field-authority sidecars. It preserves relative
names and the shared strip/gzip transport. `-`, empty and absent legacy frame
files retain the loader's existing fallback; kernel frame checks still decide.
No function, program, private root or source row is filtered, and no limit,
new helper or ordinary-call-path work was added.

The prior standalone binding failure was resolved through existing AOT
preparation inputs, not a raw-address fallback or manual row deletion.
The shared planner reads actual Native2 DWARF and AOT5 entry sites. It marks
`entry_prepare` private to holders despite its reserved instruction. Native
callable names use the same BTF-name/private-role authority as the current
rung pipeline. The host-only role discovery completes in 75.738190 seconds
with terminal child maxRSS 3087752 KiB; this is that process's RSS, not a full
guest/transaction peak. The existing `census.prepare` API repackages the same
257 original roots against all 21236 retained providers, so required private
callees outside the finite root set can close in their callers. Every selected
root compiles and emits (168.622812 seconds); none is dropped after a verdict.
The new producer plan contains 243 text targets and 14 unbound loads. These
are placement records, not a measured M4 C-definition count.

With corrected staging, real AOT5/2-GiB KVM loads all 257 programs
(25 verified/232 trusted), and **publishes 243 physical entries in one
transaction**. The source observer's entry changes from its original NOP to
a jump; all 256 source outputs and the BusyBox/virtio workloads match before
and during replacement. Actual object transport is 197768936 original ELF
bytes -> 1834844 stripped/gzip bytes, with plan and opaque sidecar bytes
checked unchanged. The run then faults on detach and correctly fails the
function check (58.142613 seconds). `entry_tables_publish+0x41` dereferences
the noncanonical table pointer `0x441f0f1ed3adc7e9` while restoring through
`entry_link_detach`. The owner log contains `linked 243`; there is no final
transaction/restoration receipt. **Restored entries are unknown, and 243 is
not the live-replaceable number.** This is a rollback kernel fault, not a
successful transaction or evidence of a full-image memory fit.

Read-only diagnosis narrows the next problem without assigning an unproven
cause. Replacement `entry_switch` builds a 24-byte publication context and
passes it as native argument five. Native2 DWARF confirms the actual five-
argument C ABI; actual AOT5 code preserves R8 and later supplies transaction
data at offset0x20 to the callback. A missing-fifth-argument explanation is
therefore unsupported. The bad second word resembles jump/NOP bytes in a
text-poke pair; pointer confusion is a hypothesis, not a demonstrated cause.
The next check follows the executing detach holder's emitted native-call
operands and source-BTF prototype. Small matching IR/objects for detach,
switch, native-pairs and table-publish/undo are retained in `rollback-inputs`.

The unchanged 33-object AOT5 control passes in 18.400378 seconds: 8 verified/
25 trusted loads, 31 entries published and restored in one transaction, and
zero pipeline/publication/restoration errors. Three temporary host transport
checks pass for nested relative names, dash frame sentinel and missing legacy
frames, while preserving opaque sidecars; no guest or new repository test
item is claimed for those checks. Independent read-only review passes the
staging patch. The larger finite check remains an explicit failure on rollback.

All jobs are terminal. Own scratch was removed after checking process
references: 399167488 allocated regular-file node bytes reclaimed; PVC file
bytes reclaimed 0. The exact compact failing runtime baseline is retained
(5116446 regular-file bytes) for the next finite repair; transient Source/
compiler directories are rebuildable and deleted. Original/full producer
inputs and all foreign/queued scratch remain untouched. Commands, raw KVM
receipts, role/preparation results, host controls, cleanup and rebuild recipes
are in `results/live-scope/current-rungs/private-holder-plan/`. No complete
transaction or guest above8GiB was started. Corrected A3/A4 receipts remain
the condition for lifting the hold. Full all-copy C-definition coverage,
full M4 and the true complete-transaction peak remain unknown.

## Retained callback identity survives provider composition (2026-11-04)

The finite rollback fault above is now explained and repaired. Original
retained `entry_switch` provider `0_10087/load.bc` uses the LLVM extern
`__ebpfos_native_address` for `entry_tables_publish`. Independently packaged
`entry_native_pairs` provider `0_10090/load.bc` uses the same spelling for
`entry_native_pair_order`. Their original `ksym:name:` annotations are
correct and distinct. LLVM links external globals by spelling, so composing
those providers merged the two references. In the actual failed detach
holder, the sort wrapper consequently stores the publication callback as
its comparator. `__sort_r` calls it with a `text_poke_pair`: the heap address,
jump/NOP bytes interpreted as the tables pointer, and fault call trace all
follow. This is an external relocation identity collision, not a missing
fifth native argument or a context-lifetime diagnosis.

The existing native-function-address module now normalizes retained annotated
scalar externs with its existing injective target-hex naming scheme. The
source-import linker does this on the target and each provider before either
LLVM link site can merge declarations. ELF and BTF variable names move
together; the native target annotation, source type/scope, declaration
properties and all LLVM uses remain intact. No runtime code, eligibility
filter, function exception or kernel change is introduced. Original provider
inputs retain enough identity to repair composition without a new Source
capture. The existing provider-closure host test now composes independently
packaged legacy callback declarations and asserts both target identities,
BTF linkage names and object emission; both existing parameter cases pass
(34.31 seconds pytest, 39.623882 outer). Independent read-only review passes.

The same deterministic 257 original roots are prepared against the complete
retained provider map, with no failed row removed (342.384851 seconds). The
new composed detach holder demonstrably stores `entry_native_pair_order` in
the sort wrapper. Real AOT5/2048-MiB KVM then passes the existing entry
replacement/rollback function check in 82.557993 seconds (82.21 pytest).
All 257 programs load, 25 verified and 232 trusted. Its final owner receipt
records **243 physical entries published and 243 restored in one real
transaction**, with zero publication, restoration and pipeline errors. The
14 unbound loads remain represented, rather than counted as replaced
entries. The continuing source observer sees the original/replacement/
original entry bytes, all 256 source outputs agree, and configured BusyBox
and virtio stdout/stderr agree before, during and after replacement.

This closes the finite publication/rollback blocker. It does not establish
all-copy C-definition coverage, a complete-image M4 number, per-scope
selection on the full rung images, or complete-transaction peak memory. The
previous retained phase analysis still supplies sampled lower bounds, not a
true full peak. Corrected A3 remains maintainer-stopped/pending and A4 was
in full admission/export at this step's initial observation; the whole-image
and above8GiB-guest hold remains in force.

All own jobs are terminal. Own completed compiler/source/test scratch was
removed after checking process references: **416690176 allocated regular-file
node bytes reclaimed; PVC file bytes reclaimed 0**. Concurrent observed free
space deltas are separately recorded and are not attributed to this cleanup.
The exact next finite compact runtime is retained (5115326 regular-file
bytes), with original plan/opaque sidecars and marker paths to its actual
runtime objects. Previous causal evidence and all original/foreign/queued
inputs remain untouched. Rebuild/rerun recipes, causal IR and objects,
receipts, test commands, review and cleanup are under
`results/live-scope/current-rungs/rollback-context/`. Next is finite scoped
selection and remaining full-definition coverage integration while the
complete-image hold remains.

## Preserve the publication target of each source-copy receipt (2026-11-04)

A source member can have copies using the same object/program at different
native targets. The existing `functions.tsv` prefix omitted that target,
`set(members)` could collapse byte-identical copy records, and the reader
assigned every surviving record to the first object/program match. This
could lose a required copy or make the existing measurement report
`source_copy_target_mismatch`. The shared writer now includes the target in
the short prefix, and the reader matches object/program/target. Scope JSON
remains opaque and mapped; it gains no heap copy. Legacy four-tab rows remain
readable. Regenerated plans require the updated reader; LIVE's existing
finite-input loader was atomically refreshed after qualification. Actual
load counts now use the loader's existing canonical `load_index`, so multiple
target records sharing one program do not multiply `loaded_programs`.

The existing host packaging test reproduces two copies with identical source
metadata and requires both distinct targets to survive serialization. It
passes (40.733330 seconds outer). The existing three real Native49 KVM
transaction controls pass (21.713004 seconds): successful and failed-workload
transactions restore both published entries; rejected publication remains
unpublished. Their shared-callable case retains two target-specific copy
records with one actual program ID and identical source JSON. Only its bound
copy has publication evidence; the unbound candidate remains explicit. No
new test item was added. The fixed-position JSON consumer now reads the last
field. Independent read-only review passes the production and focused-test
changes; unrelated dirty test removals are excluded from this commit.

The earlier direct second-name trial is retained separately: that kernel
returns EPROTOTYPE(-91) before publication, with no published/restored entries.
The trial did not establish that the second native name is the same original
source callable, so it supplies no alias-replacement pass or attribution to
a compiler/kernel regression. It is not hidden behind the passing bound/
unbound receipt check.

On the unchanged 257-root real AOT5 input, newly prepared metadata passes the
existing 2048-MiB entry/rollback KVM check (63.434305 seconds). All 257 programs
load, 25 verified and 232 trusted; **243 physical entries publish and restore
in one transaction**, with zero publication, restoration and pipeline errors.
Source outputs, continuing observer and configured BusyBox/virtio workloads
pass before/during/after. The unchanged retained 33-object legacy metadata
input also passes with this reader (14.472343 seconds): 31 entries publish and
restore in its separate transaction. These are separate finite controls, not
274 distinct definitions or full-image M4.

The existing host reader also reconstructs the complete Native2/AOT5 holder
catalog from the immutable native IR/DWARF, actual AOT entry table and native
callable roles. Discovery finishes in 1609.887967 seconds, with terminal
maxRSS 3142484 KiB across its host build/planner children. This is not a
transaction, guest or cgroup peak. The catalog contains no callable with
multiple target bindings in this cohort; the focused copy-binding regression
therefore remains separate from the real 257-root execution. Original
optimization-input coverage is absent, so existing coverage logic reports
`missing_baseline_optimization_inputs`, not a complete C-definition count.
The next exact finite input is prepared using the existing `source_copies`
and `prepare(..., component_catalog=...)` implementation. It has not yet
executed with that coverage metadata, and is not retroactively attached to
the earlier passing receipt. Its compact objects, exact compiler frames,
source records and catalog are retained for the next check.

All own jobs are terminal. Own scratch was removed after checking process
references: **108048384 allocated regular-file node bytes reclaimed; PVC file
bytes reclaimed 0**. The next finite input is 10584757 regular-file bytes;
the 84453958-byte raw host catalog is retained compressed, with a rebuild
command. Original native/NUMS inputs, earlier causal evidence and all foreign/
queued scratch remain untouched. Raw commands, first-trial refusal, completed
checks, catalog, preparation-only coverage records, review and cleanup live
under `results/live-scope/current-rungs/holder-coverage/`. At the final ledger
observation corrected A3 is externally stopped/pending and A4 is waiting for
its next export guest; neither has a terminal corrected A receipt. No complete
transaction or guest above8GiB was started. Full M4 and true full-transaction
peak memory remain unknown. Next is the finite check carrying actual required-
holder records and its existing measurement causes, while the hold remains.

## Execute the finite required-holder receipt and diagnose stale owners (2026-11-04)

The prepared holder-coverage input is now executed in real AOT5/2048-MiB
KVM, rather than joined onto an older receipt after execution. It preserves
the same deterministic 257 roots and includes the actual catalog's required-
holder records. The first run passes in 77.279177 seconds. The final focused
function check additionally requires every supplied source-copy scope and
reason to survive the guest receipt with exact multiplicity and target-aware
binding. That check passes in 156.737253 seconds: **243 physical entries
published and 243 restored in one transaction**, 25 verified/232 trusted
program loads, and zero publication/restoration/pipeline errors. The continuing
source observer, all 256 source outputs, BusyBox and virtio workload outputs
agree before/during/after replacement. Separate repeated checks over these
same inputs do not enlarge the set of replaceable definitions.

All 1030 supplied copy records are present and equal to their input records.
The existing function test gains this check without a new test item or
production module. It streams `functions.tsv`, keeps references to already-
parsed receipt copies, and consumes one expected scope at a time. It does
not retain another serialized full metadata payload. Independent read-only
review passes the final check, including legacy rows and repeated-copy
handling. This proves faithful transport of source evidence, not validity
of historical C provenance or a full-image coverage number.

The existing shared `publication_outcome(..., require_copy_coverage=True)`
predicate diagnoses the actual completed receipt. Definition credit remains
unknown. Its causes include `missing_baseline_optimization_inputs`,
`missing_emitted_source_copy`, `required_holder_copy_mismatch`, missing
emitted holders outside this finite input, incomplete emitted source locations,
and missing native holder bindings. These are evidence gaps, not compiler/
verifier/JIT refusals or proof that the definitions must remain native. No
six-number measurement command, denominator or parallel report generator is
introduced. Detailed raw per-member diagnostics are retained compressed;
the physical publication count is not substituted for M4.

The root-owner mismatch is stale producer input, not a new defect in the
current preservation mechanism. In the original Native2 `linked-ir.bc`,
`entry_switch` has its correct C name/linkage and line285. Both original
`repaired-compiled/0_10087/lowered.bc` and `repaired-prepared/0_10087/source.bc`
already rename that scope to `__wk_btf_656e7472795f737769746368` and contain
no `ebpfos.source.scopes` on the definition. Current repackaging can only
retain that already-mangled owner. Inlined owners often still match, while
the root's own copy fails the source identity join. `bb86fb952875` already
added retention before debug rebasing; current `nameBtfFunctions` uses it.
Decoding a BTF spelling or blindly renaming old metadata would fabricate
historical C identity and is not a repair. Next is fresh finite Source
lowering from the original native IR through the existing numeric-selection
splitter and current shared compiler, with IDs derived from the original-
input inventory. The full original optimization-input witness remains absent.

Corrected A3 is still externally stopped/pending and A4 has only completed
individual export batches at the final ledger observation. No complete
transaction or guest above8GiB was started. Full all-copy M4 and true full-
transaction peak memory remain unknown; the earlier retained phase samples
remain lower bounds. No full-memory gain is inferred from this finite run.

All own jobs are terminal. Own scratch was removed after process-reference
checks: **7348224 allocated regular-file node bytes reclaimed**. Compressed
raw diagnostics and the actual receipt were retained; retiring their
rebuildable uncompressed duplicates reclaimed **1912832 PVC file bytes**.
These are explicit file reclamations, not attributed global free-space
changes. Original native/NUMS inputs, the exact next finite baseline, and all
foreign/queued scratch remain untouched. Commands, completed receipts,
source-identity evidence, compressed diagnostics, review, cleanup and rebuild
notes are in `results/live-scope/current-rungs/finite-holder-receipts/`.


## Fresh original Source roots: provenance repaired, physical ABI blocker exposed

The unchanged257-root finite selection was extracted directly from the three
original Native2 modules through the shared lazy `batch_units` named selection.
No stale `reuse_lowered` input, decoded BTF spelling, successful-only subset or
new compiler path was used. Current shared stages lowered all257 roots to BPF;
the existing census packaged all257 with the complete required-provider map,
overlaid by their freshly restored provider interfaces. Providers outside the
selection remained retained historical inputs. This does not close the missing
original optimization-input witness or full-image holder obligations.

The actual AOT5/2048MiB KVM attempt completed in92.789981s. All257 programs
loaded (25verified/232trusted), but the transaction returned EPROTOTYPE(-91)
before publication:0entries published and0restored, publication_attempted=true,
publication_error=-91, restoration_error=0, pipeline_bugs=0. No rollback was
required, and the function check failed. Workload/observer agreement through
replacement and the later fidelity assertion are not claimed for this run.
These physical entry outcomes are not a C-definition M4 value; full M4 remains
unknown. The previously passing243-entry transaction remains a different input.

Fresh `entry_switch` retains the actual C owner at function_entries.c:285.
Its actual receipt now carries source_copy.observed=true for its own target;
the old receipt recorded false. The missing own-holder gap disappears. Existing
incomplete emitted locations and missing baseline optimization inputs remain.
The current source-retention mechanism already works when fed original Source;
no production-code change or metadata-name reconstruction was needed here.

The new binding refusal is concrete. The guest aborts at `cell_native_prefix`
and logs incompatible interfaces for that function, three ebpfos_core_match
copies, operations_next, operations_program_lookup and rule_func_proto. For
cell_native_prefix, original and fresh LLVM bodies take a32-bit scalar third
argument; Native2 machine code starts by consuming DX/EDX directly. Native2 BTF
still calls that argument `const btf_type *`. The passing older replacement BTF
also says pointer, whereas fresh BTF correctly describes a32-bit integer. The
native physical ABI and resident source-shaped BTF disagree. Replacing fresh
scalar metadata with the old pointer description merely to pass is unjustified.
Next extend the existing native physical-ABI/entry-binding mechanism generically
and qualify all affected interfaces. The other logged incompatibilities retain
their raw names; their exact individual causes are not inferred from this one.

Extraction took103.944237s; its extractor reports739620KiB peak RSS. Including
the tool build, the extraction job's largest child was855468KiB. Current-pass
build plus serial lowering took2793.891875s, child maximum923936KiB. Packaging
job child maximum was837752KiB; its2829.174037s elapsed includes waiting for
lowering and is not independent package time. These are child-process host
observations, not aggregate/guest/cgroup/full-transaction peaks. The earlier
retained complete-attempt phase samples remain sparse lower bounds; no new
whole-image peak or memory reduction is inferred. No complete transaction or
guest above8GiB was started; corrected A3/A4 acceptance remains the hold.

Raw commands/recipes, exact failed compact runtime input, actual receipts,
source-owner witnesses and original/fresh/old BTF, DWARF and machine evidence
are retained under results/live-scope/current-rungs/fresh-source-roots/. NUMS
retired repaired-prepared after this packaging finished; its RETIRED.md names
the owning historical rebuild recipe. The retained compact finite plan is
independent of that retired provider tree. No foreign cleanup is counted here.
All own jobs finished. Process-reference checks preceded deleting all own node
scratch:1093488640 allocated regular-file bytes reclaimed; PVC0bytes. Original
Source/native inputs, the passing baseline and all foreign/queued scratch were
preserved. The next finite failure input is retained with a rebuild recipe.


## Native producer projects optimized private formals before BTF emission

The native post-LTO preparation now invokes the existing
component_link::normalizePrivateParameters before retaining linkage names and
capturing Source. This adds three production lines, reuses one implementation,
and applies to every private callable that implementation can describe. It
changes debug/ABI metadata, not executable operands, calling conventions or
ordinary-call instructions. The earlier symbol-name-only optimizer callback
stays separate from this final full-LTO preparation.

All seven interfaces rejected by the previous finite transaction were extracted
from the original, unnormalized Native2 IR. The configured native encoder
preserves their seven distinct ELF linkage names. For cell_native_prefix,
the emitted native BTF third argument changes from pointer to the actual
32-bit scalar. llvm-diff passes and all643 allocated native bytes across the
seven bodies are identical before/after. The six other root interfaces retain
their coarse argument classes; this result does not diagnose or repair those
six publication incompatibilities. The initial system-pahole1.25 attempt could
not join three suffixed linkage names; its failed seven-name assertion remains
recorded. It was an encoder/setup limitation, not a failed scalar projection.

The existing native-record-extent KVM check now contains a private noinline
pointer-to-field promotion in its fixture. Its no-plugin native object emits
the old pointer BTF; the repaired producer emits the actual64-bit scalar.
Both encodings are asserted with the existing BTF reader. No test item or
parallel ABI implementation is added. The existing1GiB real-KVM execution
passes77.7209998s outer/77.45s pytest: all4096 native/BPF comparisons pass,
ordinary global verification remains independent, and a subsequent data-only
link still preserves the completed Source capture. The initial launcher used
an unsupported pytest argument separator and ran no tests or guest; that
setup failure is retained separately from the actual passed run.

The production whole-kernel build-native-linkage command also passes in
10.8575746s, child maximum441376KiB. The original-source host diagnostic's
largest child was711888KiB. These are finite host observations, not aggregate
or guest/full-transaction memory peaks. The retained full-attempt phase-memory
lower bounds remain unchanged; no complete transaction or guest above8GiB was
started. Corrected4 now has terminal A; corrected3 remains maintainer-paused,
so the complete-transaction hold remains.

This qualifies a shared native producer fix, not repaired publication on the
already-built Native2/AOT5 image. Its resident BTF is unchanged. The retained
fresh257-root attempt still has publication EPROTOTYPE,0published/0restored;
full C-definition M4 remains unknown. Coherent native/AOT regeneration through
the repaired producer and the other six interface causes remain next work.
Pointer/scalar compatibility was not relaxed against stale native metadata.

Read-only review found no blocking scope/code-growth issue. The code diff is
3production additions plus18fixture/test additions and1fixture deletion. Raw
actual before/after BTF and executable bytes, seven-interface observations,
commands, actual KVM, setup failures, review and rebuild notes remain under
results/live-scope/current-rungs/native-physical-abi/. All own jobs are terminal.
After process-reference checks, all own test/header/compiler scratch was
removed:129495040 allocated regular-file node bytes reclaimed, PVC0bytes.
The earlier failing compact input and original Source/native inputs remain;
no foreign or queued scratch was removed.


## Verified load warnings versus actual publication blockers

The previous native-producer report left six other incompatible interfaces
undiagnosed. The retained fresh257 receipt shows each failed its verified load
attempt with EPROTOTYPE, then loaded successfully in the existing trusted tier.
A kernel warning from that first attempt does not establish that the resulting
trusted entry cannot publish. No compatibility rule or tier policy was changed.

This step tested all six interfaces named in those warnings together:
ebpfos_core_match.11153, ebpfos_core_match.11198, ebpfos_core_match.11248,
operations_next, operations_program_lookup and rule_func_proto. The finite plan
also includes entry_switch and the existing hex_to_bin execution target. It
reuses their complete fresh Source objects, provider closures, compiler frames
and unchanged source-copy metadata from fresh-source-roots/runtime; it does not
remove a failing member inside an object, relower code or force a tier. This is
a finite transaction on the actual full AOT5 image, not a complete-image
transaction or a measurement cohort.

The existing2GiB real-KVM source-live-replace[aot-entry] check passes7.4016098s
outer/7.11s pytest. Its one transaction loads1verified/7trusted programs,
publishes all8physical entries, then restores all8; publication/restoration
errors and pipeline-bug count are0. Each of the six interfaces still has
verified_error=-91 and is actually published and restored as trusted. The
continuing worker observes the original NOP, installed JMP and restored original
bytes, and all256 source outputs agree. Configured BusyBox and virtio/block
outputs agree before/during/after. These eight physical entries are not eight
proven running C definitions: complete required-holder/baseline evidence remains
outside this finite check, and full M4 stays unknown.

The first seven-entry diagnostic already published/restored all7, but its
function check failed the instruction-change assertion because this step omitted
hex_to_bin, the fixture's actual execution target. It is not recorded as a
passing function check. Adding that original target exposed a disposable
symlink-reuse setup error before a second guest could start; correcting only
that setup produced the qualified eight-entry pass above. All failures, exact
commands, plan selection, actual guest output and per-target receipts remain in
results/live-scope/current-rungs/interface-fallback/.

Thus the six warnings are verified-load/native-call-contract failures with a
working publication fallback, not six additional outstanding publication
blockers. The fresh257 bulk abort remains the observed cell_native_prefix
physical scalar versus resident-pointer BTF mismatch. Producer repair1d7c47093f
is qualified, but not incorporated into the already-built Native2/AOT5 pair.
Next regenerate a coherent pair through that producer before replaying the
retained failed cohort; subsequent bulk blockers remain unknown. Do not weaken
pointer contracts or invent metadata for the old image to bypass this failure.

Corrected rung4 has terminal A/B receipts; corrected rung3 A is still pending
at this step's ledger observation. No complete transaction or guest above8GiB
was started. Retained full-attempt sparse memory-phase observations and unknown
true peaks are unchanged; this finite result makes no full peak-memory claim.
All own jobs are terminal. After /proc command/cwd/exe/fd reference checks, this
step's entire own scratch was deleted:184320 allocated regular-file node bytes
reclaimed, PVC0bytes; observed node net free change225280bytes is not substituted
for owned-byte accounting. Original inputs and foreign/queued scratch remain.


## Apply physical-formal projection to the recorded AOT native producer

The prior native producer repair1d7c47093f covered the standalone whole-kernel
native-linkage producer. Native2's recorded native build instead uses the
init-sections.so producer built by tools.aot.build from function_sections.cpp.
That existing route retained linkage names but did not project IPO's private
formals. Rebuilding through it alone would therefore miss the earlier repair.
This is an integration gap, independent of the six warning interfaces whose
trusted publication/restoration already passed in946952158d.

The AOT producer now invokes the same normalizePrivateParameters implementation
in its final-LTO NativeLinkageNames pass. Its existing frontend/OptimizerLast
invocation remains names-only: a compiler-internal finalLTO argument selects
the final callback, after argument promotion/dead-argument elimination. No
function-body, calling-convention, runtime check, wrapper, tier policy or
compatibility relaxation is added. NativeCaptures changes already present in
the shared working file are foreign and excluded from this step's owned patch.

The host control extracts the same seven actual interfaces from the original
Native2 linked-ir.bc and runs both before/after AOT producers through real
ld.lld full LTO. The configured native encoder retains all seven distinct
linkage names. cell_native_prefix third-formal BTF changes from pointer to the
actual __ebpfos_bits32 scalar. LLVM instruction comparison passes, and all577
allocated bytes across8sections are identical between these two host LTO arms.
These are before/after re-LTO controls, not a byte comparison against the whole
running Native2 image. They do not establish any new full-image outcome.

The existing native-record-extent KVM check now asserts the private promoted
formal in three native BTF objects: no-plugin pointer, whole-kernel scalar64,
and AOT-producer scalar64. It lowers the actual AOT producer's saved optimized
IR and links that producer's native object as its execution oracle. The same
1GiB real-KVM check passes99.9310218s outer/99.68s pytest, with all4096
native/BPF comparisons agreeing and independent ordinary verification. The
existing data-only-link Source-capture guard remains in the check. No test
item was added. The existing LTO section/linkage regression also passes0.80s
pytest; its369.1719321s outer command includes shared test prerequisite builds.
The production compile_pass build of the AOT producer passes10.3741046s,
child maximum400152KiB, output250032bytes. Whole finite job largest-child RSS
871580KiB is not an aggregate or full-transaction peak.

Read-only review found no blocking issue. The live before/after producer
controls include the same unrelated foreign NativeCaptures working changes;
the extent fixture does not exercise initializer lowering, and this step makes
no claim for or ownership of that draft. Raw exact commands, producer sources,
owned patches, before/after real-input BTF and executable bytes, fixture BTF,
actual guest and rebuild recipe remain in
results/live-scope/current-rungs/aot-native-physical-abi/.

The recorded native production route is now wired to the qualified projection;
the already-built Native2/AOT5 objects and resident BTF remain unchanged.
Next regenerate a coherent native/AOT pair before replaying the retained
fresh257 failed cohort. Its last actual bulk result remains EPROTOTYPE before
publication; subsequent blockers and the full C-definition M4 number remain
unknown. Corrected rung3 A was still pending at this step's ledger observation,
so no complete transaction or guest above8GiB was started. Retained sparse
full-attempt phase-memory bounds remain unchanged; no new full peak reduction
is claimed. All own jobs finished. After process-reference checks, all own
test/header/compiler scratch was deleted:258265088 allocated regular-file node
bytes reclaimed, PVC0bytes. Original and foreign/queued inputs were preserved.


## Real AOT rollback after workload error and termination

After the finite successful publication in946952158d, the next question was
whether the same actual AOT5 transaction restores its entries when the workload
returns an error or is terminated. This step reuses every original complete
object for the six earlier EPROTOTYPE warning interfaces, plus entry_switch
and hex_to_bin. The retained fresh Source objects, compiler/provider closures,
frames, opaque source-copy metadata and automatic tier selection are unchanged.
No production code, compatibility rule, wrapper or tier override was added.

One2GiB real-KVM guest runs two independent transactions sequentially. Each
runs the original configured BusyBox and virtio/block workloads while published;
one workload then exits7, the other terminates itself with SIGTERM. The live
image-link parent survives, observes that child outcome, explicitly detaches,
writes its existing transaction receipt and returns the original status. These
are workload-failure checks, not abrupt owner-process death or crash recovery.

| Case | Owner status | Loaded | Published in this transaction | Restored in this transaction | Publication / restoration errors |
|---|---:|---|---:|---:|---|
| Workload exits7 | 7 | 1verified,7trusted | 8 | 8 | 0 / 0 |
| Workload receives SIGTERM | 143 | 1verified,7trusted | 8 | 8 | 0 / 0 |

Both actual receipts have publication_attempted=true and pipeline_bugs=0; each
of the eight target records says published=true and restored=true. The external
continuing worker remains live across both transactions. Its observations and
the direct before/during/after snapshots show original NOP, installed JMP and
exact original-byte restoration, with all256 source results agreeing in every
record. Configured BusyBox and virtio/block stdout/stderr agree across each
transaction's before/during/after phases. The complete finite diagnostic passes
in17.3932096s, including preparation/staging and both transactions. Its largest
reported child RSS165256KiB is not a guest/full-transaction aggregate peak.

The target selection covers all six previously logged non-cell warning
interfaces and retains whole objects rather than removing individual members.
This closes two real workload-outcome rollback controls on the full AOT5 image;
it is not a complete-image replacement. The eight physical entries in each
receipt are not a C-definition M4 number, and the two transactions must not be
summed into a sixteen-definition result. Required-copy/baseline gaps remain
unchanged. The retained fresh257 bulk input still aborts at the observed
cell_native_prefix physical-scalar versus old resident-pointer BTF mismatch.
Producer integration6347fe2dfe is qualified but has not regenerated the running
Native2/AOT5 pair. Coherent regeneration and the subsequent bulk blockers
remain next work; full-image M4 remains unknown.

Corrected rung4 has terminal A/B; corrected rung3 A remained pending in the
ledger at this step's observation. No complete transaction or guest above8GiB
was started. Retained full-attempt sparse phase-memory analysis and unknown
true peaks are unchanged; no new full peak-memory reduction is claimed. Actual
guest/serial, exact launch, original input locators, validation recipe, both
per-target receipts and the rebuild recipe remain under
results/live-scope/current-rungs/workload-rollback/. All own jobs finished.
Process-reference checks preceded deleting the entire own completed scratch:
110592 allocated regular-file node bytes reclaimed, PVC0bytes. Original inputs,
prior failure capsules and all foreign/queued scratch were preserved.


## Real AOT owner-death rollback and immediate republication

The preceding error/SIGTERM controls kept image-link alive to detach explicitly.
This finite check instead kills the live owner with SIGKILL after publication,
while its workload and the separate continuing source worker remain alive.
It reuses the unchanged eight complete fresh Source objects, frames, opaque
source-copy records and automatic tiers from the prior actual warning-interface
cohort. No production code, compatibility rule or test module was changed.

The real AOT5 image runs in a2GiB KVM guest. The owner loads1verified/7trusted
programs and logs linked8. Its actual link fdinfo contains all8target-BTF-ID /
program-ID pairs; these match all8original loaded-program records, joined by
the unchanged target IDs in the subsequent genuine transaction receipt. The
owner then dies with status137. Its workload stays alive until after the
restoration observation; the external worker continues throughout.

The existing guest runner's serial callback uses a temporary QMP Unix socket to
read16physical text bytes for every selected entry before publication, while
published and after owner death. Addresses come from the retained AOT ELF
symbols and PT_LOAD virtual/physical mappings; this image has RELOCATABLE=n.
The VM is stopped only for each short read-only snapshot, then continued.
Every selected entry has an installed JMP in the published snapshot and exactly
its original16bytes after SIGKILL. The hex_to_bin physical snapshots also match
the independently read source-module headers. No kernel call-path probe,
wrapper, memory mutation, new loader or persistent debugger was installed.

The killed owner writes no final transaction receipt, as expected. Its absence
is retained, and no synthetic restoration/M4 receipt is created. Direct physical
text observations establish this entry-close rollback control, not full running
C-definition coverage or reclamation of every escaped code graph. This tests
owner death after completed publication, not every possible interruption point.

After the killed workload is released, a fresh owner uses the same plan in the
same guest. Its real independent receipt reports8entries published and8restored,
1verified/7trusted, publication/restoration errors0 and pipeline_bugs0. Immediate
republication is therefore not blocked by an orphan reservation in this run.
The continuing worker observes both replacement epochs and exact restoration;
all256 source outputs agree in every record. Configured BusyBox and virtio/block
outputs/stderr agree before publication, while published, after owner death and
during the retry. The complete finite diagnostic passes10.2258840s including
preparation, snapshots and the independent retry; snapshot pauses make this no
performance comparison. Largest-child RSS159848KiB is not a full peak measure.

These are8physical entry observations and a separate8-entry retry, not sixteen
C definitions or a completed whole-image transaction. Full M4 remains unknown.
The old Native2/AOT5 resident BTF remains unchanged; coherent regeneration
through6347fe2dfe is still needed before the retained fresh257 failed cohort can
advance beyond cell_native_prefix. Corrected rung3 A remained pending in the
ledger at this step's observation, so no complete transaction or guest above8GiB
was started. Retained full-attempt sparse phase-memory bounds and unknown true
peaks are unchanged; no new full peak reduction is claimed.

Raw exact script/rebuild recipe, QMP command/response transcript, all per-target
physical snapshots, published-owner fdinfo/load join, actual guest/serial and
the genuine retry receipt remain under
results/live-scope/current-rungs/owner-death/. All own jobs finished. After
process-reference checks, the entire own scratch and temporary monitor socket
were removed:110592 allocated regular-file node bytes reclaimed, PVC0bytes.
Original inputs and foreign/queued scratch were preserved.


## Complete retained Native2 producer and matching native oracle (November 4)

The committed AOT native producer repair6347fe2dfe now reaches the complete
retained Native2 main LTO input, rather than only the seven-interface control.
Both actual LTO arms and native BTF encoders finish. All5,708,137 allocated bytes
in27,715 sections and174,539 normalized allocated relocations agree. The resident
cell_native_prefix third formal changes from a pointer description to the actual
four-byte __ebpfos_bits32 integer. Upstream llvm-diff18 crashes with SIGSEGV on
these complete inputs; this is explicitly not a complete LLVM instruction
comparison pass. Preprocessed producer inputs, actual allocated-byte/relocation
models, BTFs, commands and the crash remain under
results/live-scope/current-rungs/native-all-formals/.

A current native-only rebuild through tools.aot.build also succeeds in496.478s,
with largest-child RSS3,618,396KiB. Its own BTF reports the same corrected third
formal. The matching existing test_source_live_replace[native] oracle passes in
24.43s in real KVM: all256 byte observations and configured BusyBox/virtio outputs
agree before/during/after. Outer477.073s includes lock waiting and observer-module
setup; two earlier fixture-build failures remain raw and started no guest.
The successful fixture uses modules_prepare and the actual vmlinux.symvers,
without a modpost warning bypass. Native command/config/source observations,
formal record, fixture and actual guest output are retained under
results/live-scope/current-rungs/coherent-abi/ and its durable native input root.

This finishes whole-native producer/output qualification for the ABI repair.
The retained-LTO byte comparison excludes non-LTO arch inputs; the new native
build captures those as separate Source modules. The native control publishes
no AOT replacement. No new full-image publication/restoration receipt or M4
number follows from these results; the matching AOT and finite transaction
remain necessary.


## Lazy native-reader materialization (November 4)

The types phase eagerly materialized a native body and its debug graph before
consulting function-header facts already available in lazy bitcode. The existing
NativeReadonlyBodies implementation now evaluates those same header predicates
first. Exact-definition and debug/body proofs still follow materialization.
No predicate, refusal or production check was added; independent review found
no admitted-set change. The production delta is two comment lines net.

An actual in-flight full-image Source unit (0_975) was replayed through the
before/current types pass: wall time fell from11.69s to0.36s and peak RSS from
696624KiB to123524KiB, with identical LLVM instructions. Three retained real
Source units also compiled in both arms: combined wall90.92s to56.65s, user27.33s
to8.39s, peak697552KiB to322940KiB. Lowered instructions and allocated ELF/BTF
bytes agree for all three. The installed BusyBox time reports RSS four times
its actual KiB value; these values use the separately calibrated correction,
not an uncorrected transcript. These are compiler-phase results, not a measured
whole-transaction peak reduction; the prior sparse guest timelines still do
not establish the killed transactions true peak.

The existing positive header-layout/native-reader KVM test passes89.31s on the
ABI-correct rebuilt native image. It exercises the actual import and current
field layout. The committed qualification recipe now runs directly without a
shared test lock, as directed by the maintainer. The current profile rebuilt
kop-bindings and assembly after NORULE deleted their stale refusal. The existing
cache-policy host case also passes0.71s; the supported read-only cache policy
avoids optional large cache writes without introducing a quota or new check.

Raw comparisons remain under results/live-scope/current-rungs/readonly-materialization/;
current KVM receipt and serial/export artifacts are under readonly-policy-unlocked/.
The finite qualification scratch was removed by the existing recipe. This test
publishes no entry replacement, so it supplies no new M4 transaction count.
The ABI-correct complete AOT and a finite publish/restore transaction are next.


## Complete projected-formal class: matched finite AOT control (November 5 UTC)

The corrected Native BTF identifies79 functions with97 projected private
formals. All79 actual current Source units were already extracted by the
complete Source job. The committed qualify_projected_formals.py recipe adds
the existing hex_to_bin observer and follows the recorded callee graph for
non-callable private providers:89 actual units, with no function-name remapping,
handwritten Linux body, class cap or production policy change. Original inputs
and the independently running full Source job remain unchanged.

All89 units compile through the existing compiler. Existing census preparation
passes144.711s, pool binding41.809s, actual Native KVM JIT/export61.543s and cold
AOT link172.019s. The finite image boots and runs the configured before-phase
BusyBox and virtio workloads. It is a class control with the remaining kernel
native, not the complete rung image or a new M4 measurement.

The actual live transaction then fails before publication:15 programs verified,
74 trusted, publication error EPROTOTYPE(-91),0 entries published and0 restored.
The existing KVM test fails20.80s pytest /21.262s outer. The kernel identifies
ip4_addr_string as its first incompatible callable. Its six parameter chains
match Native and final AOT, but its loaded result is the64-bit
__ebpfos_address_result encoding while Native/AOT declare char*. ip4_string has
the same result-encoding difference. Native and final AOT preserve the repaired
cell_native_prefix third formal (__ebpfos_bits32, integer4bytes); its prepared
program agrees. The formal repair was not reverted by cold linking. This does
not establish successful cell publication because the batch never publishes.

The retained Native kernel source predates NORULE removal of the callable
prototype refusal. Current function_contract.h resolves the compiled function
address without that prototype comparison. The next retry must refresh the
Native/AOT cohort with the existing deletion; no new type exception, check or
pointer-result metadata disguise was added. Full-image publication and rollback
remain unqualified, and no complete transaction was started.

An earlier full historical-export diagnostic failed at final link on old
private .str.* identities absent from the rebuilt native cohort. Those symbols
are present in original Native2. That mixed-version path supplies no compatible
image or publication result and was not repaired with suffix aliases. Raw logs
are under results/live-scope/current-rungs/historical-export-diagnostic/;
matching class inputs, phase receipts, actual guest/serial and failed transaction
are under projected-formals/. The class recipe removed its finite scratch on
exit. Active Source scratch and the queued Kbuild work remain below15GB total.

### Refreshed Native cohort and toolchain blockers, 2026-11-05 UTC

The next finite control uses a newly built Native kernel with the already
removed callable-prototype refusal. Its actual optimized LTO input, original
frontend optimizer inputs and both non-LTO Source modules are retained under
/workspaces/LIVEAOT-inputs/coherent-abi/current-native. The updated committed
qualifier derives the projected-formal class and private-provider closure anew
from this Native BTF and every Source module; it borrows neither earlier unit
IDs nor earlier callable names. It also builds the existing observer module
against the matching Kbuild output. Native feature capture boots successfully.

All85 selected units compile. Preparation passes68.674s and pools11.465s.
Real Native KVM JIT/export passes17.374s, producing104 manifest entries,
including19 compiler-created additional functions. This remains a finite class
control with the rest of Linux native; it supplies no M4 coverage number.

The first cold-link attempt exposed strict C11 in the shared CMake tool helper:
Linux's x86 decoder uses GNU typeof. Commit42dc49b571 restores GNU extensions
for that existing target. The retry exposed uncaptured declared test sources
outside the fixed capture glob. Commita736722d828 makes the existing tool()
source loop capture each declared source directly. Both fixes preserve other
workstreams' CMake edits and add no guards. The subsequent retry configures CMake and
builds the decoder successfully, then reaches the production AOT linker.

That linker now fails on an additional export named
__wk_btf_5f7072696e746b2e656270666f732e76612e30
(the BTF spelling of _printk.ebpfos.va.0). Its entry-33-1.o defines show_ldttss,
not that declared function. The analogous va.2 entry-33-2.o also defines
show_ldttss. Symbol inspection establishes an identity mismatch; it does not
establish that their instruction bytes are the same. Raw link-retry2.log and
all104 exported objects remain under current-projected-formals. The next repair
is the generic subprogram export/link identity path. No renaming workaround,
new refusal, stale export substitution or complete transaction was added.
The current AOT image did not finish linking, so live publication and rollback
were not reached and no live count was measured.

The obsolete Source compilation against the earlier refusal-containing Native
cohort was stopped after its compiler children exited. Its partial diagnostic
rows are retained as coherent-abi/superseded-source.partial.jsonl.gz; its queued
and intermediate outputs are regenerable with the existing whole-kernel
compile-source command, the earlier Native image/compiler and its retained
source-modules.json. They were removed rather than extended into a stale image.
Finished node-local Kbuild scratch is also rebuildable: tools.aot.build with
--native-only, this frozen kernel.config and a separate disposable Native output
restores the normal Kbuild scaffolding; retain this cohort's Native objects and
restore native-initcalls.lds for its retained-object link. Its Source/Native,
compiler, prepared inputs, observer module and successful exports remain on the
Workspace volume. The two toolchain build fixes are qualified; full-image and
per-scope publication/restoration remain pending.

### AOT request transport and finite transaction, 2026-11-05 UTC

The additional-function failure was caused by a lost request input, not an ELF
spelling difference. runtime/aot/export.h supplies func_index=i, and the x86
JIT already selects that subprogram correctly. bpf_prog_get_info_by_fd declared
its local request without copying the userspace payload. NORULE19b1db021 had
removed the transfer along with the surrounding refusal. The retained
entry-33-{0,1,2} text sections are397bytes and byte-identical show_ldttss bodies.
Restoring only the existing copy_from_user transfer fixes the selector, flags
and relocation inputs for every AOT request. No admission or EFAULT branch was
restored. Kernel commite78ef91c9 records this two-line data-path repair.

Kernel commit9fd47abf4 also completes REVIEW-045: it deletes the second AOT
entry-site table declarations and scanner. The producer already emits the
common native-entry table; both compiler and kernel now consume that same
representation. The change removes18 lines and adds no replacement predicate.
In particular, no new core_kernel_text check was kept in the common reader.

A fresh Native build retains its actual LTO input, frontend optimization inputs
and two non-LTO Source modules in coherent-abi/request-native. The existing
root/helper KVM regression passes126.11s, including257 actual native/compiled
execution comparisons. The matching Linux projected-formal class then compiles
all85 selected units. Preparation passes57.255s, pools28.655s, real KVM
JIT/export44.056s and the AOT cold link441.558s (including toolchain work, not a
performance comparison). The specialized _printk export now defines its own
BTF function name instead of show_ldttss. No rename or stale-object substitute
was used.

The existing test_source_live_replace[aot-entry] passes28.76s pytest /29.026s
outer on that finite AOT image. One real transaction publishes57 entry sites
and restores all57; publication_error=0, restoration_error=0, pipeline_bugs=0.
The loader admits30 verified and55 trusted programs. The existing all256-value
observer and configured BusyBox/virtio workload comparisons pass before,
during and after replacement. These are entry-site results for a complete
failure-class control, not the full-image live-replaceable definition number.
The remaining kernel code is native and no complete-image transaction ran.

The class retries also exposed a host launcher regression: command.py added
/tools to sys.path, allowing tools/queue to shadow Python's standard queue.
Commitb1b2d61d4d uses the package-qualified tools.kvm_guest import from the
repository root. Feature capture then boots successfully. The class recipe now
consumes the already built compiler-current snapshot rather than rebuilding
it after each later-stage failure. The compiler identity is that retained
snapshot, not the HEAD at the retry. The earlier link-units path() build error
was corrected in the shared tree before this passing run.

Raw phase receipts and the actual transaction are retained under
results/live-scope/current-rungs/request-projected-formals; the focused
regression is under request-transport. Native/Source inputs, compiler tools,
prepared programs, successful exports, observer and finite AOT image remain
on the Workspace volume. Finished node scratch is removed; native-initcalls.lds
retains this cohort's linker ordering alongside its frozen inputs. Rebuild
Kbuild scaffolding through the existing native-only build into disposable
outputs, then restore that ordering for the retained-object link as described
above. No foreign scratch or active input was removed.

Next is the complete matching Source/AOT preparation and then one complete
transaction without the test lock when at least12GB is available. The old full
Source compilation belonged to a different, refusal-containing Native cohort
and cannot establish this number. At closure the node reports8GB available;
no larger job was started below the maintainer's floor. The full-image and
per-scope results remain pending.


## Retained Source ELF storage, 2026-11-05

The matching complete Source build started with16GB available and the existing
16-worker default, without the test lock. Its first645 completed units all
compiled. The volume had only17GB free. Reading every completed ELF finds
207,925,736 bytes of files, including188,536,903 bytes of DWARF and DWARF
relocation payload (90.7%),16,831,216 bytes of BTF/relocation payload and549,924
allocated payload bytes. This is a partial real-Linux corpus, not a projected
full-image size. The owned producer was stopped deliberately (143) before
continuing that redundant retention; no compiler rejection or OOM is claimed.
Its completed journal is retained in raw-source-elf/full-source.partial.jsonl.gz.
No final compilation manifest or full-image receipt was produced.

Commit234cd85765 extends the existing pack_object implementation to retain
uncompressed ELF when requested. Successful compile_source outcomes, including
restored outcomes, use that operation before retention/cache publication.
It removes DWARF with the same upstream llvm-objcopy --strip-debug operation
already used for runtime packing. Source and lowered bitcode remain intact;
the existing AOT preparation reads those and emits its own packaged programs.
The raw ELF format, code, BTF, symbols, stack and source-origin records remain
available. There is no new check, refusal, wrapper, pipeline or test count.

The existing tier transaction test now compares compact raw ELF with the
already-qualified decompressed packed ELF, verifies in-place idempotence,
and actually loads the raw compact object. Its fixture ELF changes from9648
to5728 bytes; retained code/BTF/stack section comparisons pass. The first
invocation used request-native, whose module BTF is disabled: it returned-2
before loading/publication. An older module-enabled cohort could publish and
restore but its older loader wrote the current function metadata incorrectly,
so JSON parsing failed. With that retained module-enabled Native/fixture and
the current retained loader, the existing success test passes8.97s: two entry
sites published/restored, publication/restoration errors0, pipeline_bugs0.
These environment retries add no production workaround.

The existing header-layout KVM check exercises compile_source and its retained
IR retry; the existing real-Linux test_source_live_replace[aot-entry] also
passes. Together they take75.33s. The latter publishes57 entry sites and
restores all57 in one transaction, with30 verified/55 trusted loaded programs,
publication/restoration errors0 and pipeline_bugs0. Its observer and configured
workload comparisons pass. This remains the finite projected-formal class;
it is not the full-image live-replaceable definition number. An independent
read-only review of234cd85765 finds no blocking correctness or scope issue;
net code/test growth is14 lines across three existing files.

Raw logs, storage observations and actual guest receipts are under
results/live-scope/current-rungs/raw-source-elf. Completed Source units and
logs remain in coherent-abi/request-full/compiled for the existing
compile-source --reemit-codegen continuation against request-native's three
captured Source modules. Re-extraction regenerates queued inputs; no synthetic
final manifest is needed. Finished owned node scratch is removed. Next is
that complete Source/AOT build, then the unlocked complete transaction with
at least12GB available. Full-image publication/restoration, per-scope selection
and a new whole-transaction peak remain unmeasured.


## Preserve interrupted Source memory receipts, 2026-11-05

The matching full Source build resumed through the existing CLI with its
16-worker default and22GB available. It completed2391 units, all compiled,
before the Workspace container was OOM-killed at07:13:14UTC. The container
restarted at07:13:19UTC, retaining the same Pod/PVC. No complete AOT transaction
had started and no final compilation manifest was published. The root job
was already paused after available memory fell to3GB; its active compiler
children were allowed to finish. A subsequent sample showed11GB available.
Other substantial jobs were active, but these observations do not establish
the exact trigger or causal attribution. The Source aggregate peak is unknown.
The local infrastructure incident is recorded in
agent-sight/server-manage, incident-logs/2026-11-05-ebpfos-workspace-oom.md.

Node Ready and Workspace execution recovered without a host reboot or manual
restart. The declared Workspace bootstrap restored its toolchain; no host,
Pod, storage, permission, scheduling or resource configuration was changed by
LIVE. Source inputs, compiler snapshots and completed Source journal remain
on the PVC. The interrupted journal and container termination facts are
retained under results/live-scope/current-rungs/peak-receipt.

The existing compile_source RSS observer previously retained its peak only
in RAM, writing compilation-metrics.json in the finalizer. The OOM therefore
removed the observation needed to diagnose the attempt. Commit1ca3bf23a4
moves that same writer into the existing observer, atomically replacing the
same JSON file after each one-second sample and taking a final sample on
normal/error completion. The schema, sample interval and compiler decisions
are unchanged. No check, refusal, resource cap, new report path or module is
added. The interrupted record remains explicitly complete=false.

The existing header-layout KVM check now starts the real compiler CLI in a
fresh output directory, waits for its first atomic receipt, then kills its
own process group. Commit570da0693a requires an actual SIGKILL return code,
so an ordinary CLI error cannot satisfy this control. The receipt survives
with complete=false and peak_job_rss_bytes27267072. Normal compilation and
its retained-IR retry also pass; the final retry receipt has complete=true,
peak_job_rss_bytes48394240 and wall_seconds0.083219. These are one-second
sampled RSS observations for this focused control, not a full Source or
transaction peak. The two current Native header layouts and the actual
compiled execution agree in KVM. The existing test passes27.62s; no test
node was added. Independent read-only review finds no remaining blocker after
the SIGKILL assertion; production growth is five lines and test growth25.

Finished owned node scratch is removed. This step repairs interruption
evidence, not the OOM's unestablished cause or a measured memory reduction.
Next is resuming the complete matching Source build from its keyed journal,
then full AOT preparation/export/link and the unlocked complete transaction
with at least12GB available before each heavy phase. Full-image publication,
restoration, per-scope selection and the M4 definition number remain pending.


## Stream Source submissions through active workers, 2026-11-05

The Source controller submitted the entire extractor iterator to the executor
before collecting any completed result. The executor restricted active threads,
but its pending-future dictionary and queued row arguments grew with the whole
corpus. Commit df96a8d2fb consumes another extracted unit only after collecting
a completed worker result. The existing worker count supplies the submission
window; no compiler decision, refusal, input selection or default changes.
Every input is still attempted, and final rows retain extraction order.

The existing header-layout Source KVM check now observes executor submissions
with one worker and requires the preceding result to have been collected. It
uses the real compiler, repeats the retained-IR retry, checks the surviving
SIGKILL receipt and executes the compiled layout in real KVM. It passes37.45s.
The first invocation failed during pytest setup because the owned basetemp
parent did not exist; creating that data directory allowed the unchanged test
to run. Raw receipts are under results/live-scope/current-rungs/source-worker-stream.
The final retry sampled RSS44929024 bytes; the interrupted receipt sampled
RSS27295744 bytes. These tiny controls do not establish a whole-image peak
or explain the maintainer-reported17.7GB Python victims at06:17/06:28UTC.
The Workspace cannot read dmesg, and no retained host-PID mapping identifies
those victims as LIVE. Attribution remains unknown.

Workspace startup was complete before this test: the Coder agent and toolchain
were running and no envbuilder/package installer remained. No complete Source
job was started in this step. The operator now requires LIVE whole-image
Source invocations to use at most six workers, with at least12GB available
before starting beside rung1. Its queue-owned eight-worker job was untouched.
Owned test scratch is removed after retaining the receipts. The production
diff adds seven net lines in the existing module; the existing test adds17.
No test node, compiler check or new execution layer was added. Next is the
matching full Source continuation with --jobs6, followed by full AOT export
and the actual publication/restoration transaction. Full-image M4 remains pending.

## Retained live-control failures after the 2026-11-05 one-shot

TEST's 13:40 UTC guest run reported `[runtime-view]`, `[aot-view]` and
`[aot-entry]` failing at committed main `debe3ea16e` with retained inputs.
Focused real-KVM reruns at `b7aab37b63` and pinned kernel `9fd47abf4d`, with
a loader built from that same committed source, separate three causes. No
production or test code changed, and no Source, export or image-link producer
stage was replayed.

The one-shot selected the finite projected-formals bundle rather than the
documented control configs: `EBPFOS_LIVEAOT_CONFIG` was unset and
`EBPFOS_LIVEAOT_INPUTS=/workspaces/LIVEAOT-inputs/coherent-abi/projected-formals`,
whose `kernel.config` has `# CONFIG_CGROUPS is not set`. The view cases
therefore stop at `mkdir /sys/fs/cgroup` before publication: input selection,
not a replacement defect.

The second cause is the retained scoped pair's rule-link ABI. Its kernels
(Native #5 Oct 30 19:54, AOT #6 Oct 30 19:56) predate two kernel changes:
`5e741d1bb` (Oct 31) replaced the rejection of any nonzero
`link_create.target_fd` with decoding that fd as the cgroup scope, and
`66de86a57` (Nov 3) deleted `BPF_KERNEL_RULE_SCOPED_FUNCTIONS` from the UAPI
that `kernel_rule.h` still requires the Oct-30 kernels to see. A four-way
matrix over exactly those two variables, each loader built from committed
source with one or two edited lines, shows the pair needs *both* legs:

| flag bit | `target_fd` | `runtime-view` |
|---|---|---|
| absent (committed source) | `cgroup` (committed source) | `-EINVAL`, linked 0 |
| `SCOPED_FUNCTIONS` defined | `cgroup` | `-EINVAL`, linked 0 |
| absent | `0` | `-EFAULT`, linked 0 |
| `SCOPED_FUNCTIONS` defined | `0` | pass, linked 2, restored 2 |

The passing leg also passes `aot-view` (linked 2, restored 2,
`pipeline_bugs 0`) with matching BusyBox and virtio output in every phase and
`during.bin` differing from `before.bin`. The Oct-30 pair's own loader
(`/workspaces/LIVEAOT-inputs/build/image-link`, Oct-30 source) also publishes
and restores 2 entries, but it writes the staged `functions.tsv` scope suffix
unquoted, so the transaction JSON is not parseable and the check fails at
`json.loads`; that receipt defect is in the older loader, not the pair.

Neither the current loader nor the test is at fault on the documented pair:
the pair's kernels implement a rule-link ABI that current committed source no
longer targets. A post-ABI pair settles the rule-link question. The Nov 4
`plt-inputs/timing/current` kernels (#6/#7, Nov 4 08:38/08:42, after
`66de86a57`) have `CONFIG_CGROUPS=y` and `CONFIG_EBPFOS_PTVIEW=y`. Run with
the committed loader, which sends `function_flags 0` plus
`--cgroup /sys/fs/cgroup/canary`, `aot-view` reaches
`publication_error 0` with linked 2 and restored 2, and `runtime-view` does
not: it returns `-EOPNOTSUPP` with linked 0. The rule-link ABI is therefore
satisfied by the committed client on a post-ABI kernel, and the documented
pair's `-EINVAL` belongs to the pair.

The post-ABI pair is still not a live-replacement pass. Its native side
rejects `hex_to_bin` with `R1 invalid mem access 'mem_or_null'` under the
one-instruction program, so the entry stays trusted (`loaded hex_to_bin
trusted`) and `before.bin`, `during.bin` and `after.bin` are byte-identical:
the two published and restored links changed no entry bytes. This is a
separate cohort gap in a Nov-4 native image, not the rule ABI, and it does not
qualify the nov-4 cohort for live replacement. The pair's own fixture carries
no `/proc/entry_link_source`, so these runs supplied the Oct-30
`entry_link_source` fixture from `/workspaces/LIVEAOT-inputs/fixture.ko`; both
carry the same `7.1.8+ SMP preempt mod_unload` vermagic, and the busybox
workload output matches in every phase.

The same four-entry plan and the same committed loader give three different
entry outcomes on three kernels, so the remaining live-replacement blocker is
the kernel, not the plan:

| kernel | build | `hex_to_bin` | publication |
|---|---|---|---|
| `LIVEAOT-inputs/native` | #5, Oct 30 19:54 | verified (3 insns, 106 B) | linked 2, restored 2, replaced |
| Nov-4 `plt` | #7, Nov 4 08:42 | `-EACCES`, `R1 invalid mem access 'mem_or_null'` | linked 2, restored 2, no bytes changed |
| rung6 `native-symbols` | #50, Nov 5 07:50 | `-EINVAL`, `arg#0 reference type('UNKNOWN ') size cannot be determined` | linked 0 |

Two runs separate what rung6 blocks. With the retained four-entry plan, rung6
fails `hex_to_bin` at `arg#0 reference type('UNKNOWN ') size cannot be
determined` (`-EINVAL`) and publishes nothing, although its own export lists
that function as `verified` and carries the body as `entry-296-0.o`. With
rung6's own 85-entry `request-projected-formals` plan, the loader links no
entry and reports 16 trusted and 69 pipeline-bug members; 17 members reject,
several at `-EPROTOTYPE` with the "compiled callable is incompatible"
warning. Rung6's frozen source still prints that warning at
`kernel/ebpfos/function_entries.c:119`, which kernel `4cb207036` deleted, so
the rung6 image cannot be the post-deletion pair. The concrete next step is an
AOT image from a source that has both the refusal removed and
`CONFIG_CGROUPS` set; no available pair has both today.

The third cause is `[aot-entry]`. The projected-formals AOT image (#3, Nov 5
01:20) still carries the "compiled callable is incompatible" refusal deleted
in kernel `4cb207036`; `ip4_addr_string`'s `char *` versus
`__ebpfos_address_result` result encoding trips it and publication returns
`-EPROTOTYPE` (`-91`). The loader built at the pin reproduces the identical
`-91`, so the loader is not the cause. The documented entry control
(`live-entry-control.json`, repaired Native2 plus single-entry-table AOT5)
passes on committed main: linked 2, restored 2, `publication_error 0`,
`pipeline_bugs 0`. The refreshed cohort at
`/workspaces/LIVEAOT-inputs/coherent-abi/request-projected-formals`
(AOT Nov 5 06:11, refusal string absent) passes the same node with the same
loader: 85 functions, linked 57, restored 57, verified 30 / trusted 55,
`publication_error 0`, `pipeline_bugs 0`.

| Case | Inputs | Loader | Result |
|---|---|---|---|
| `aot-entry` | documented entry control | built at `b7aab37b63` | pass, linked 2, restored 2 |
| `aot-entry` | `request-projected-formals`, Nov 5 06:11 | built at `b7aab37b63` | pass, linked 57, restored 57 |
| `aot-entry` | `projected-formals`, Nov 5 01:20 | built at `b7aab37b63` | `-91` |
| `runtime-view`, `aot-view` | documented scoped pair | built at `b7aab37b63` | `-22`, linked 0 |
| `runtime-view`, `aot-view` | documented scoped pair | same plus both ABI legs | pass, linked 2, restored 2 |
| `runtime-view`, `aot-view` | documented scoped pair | Oct-30 loader from the pair | publishes 2, unparseable receipt |
| `runtime-view`, `aot-view` | `projected-formals` | built at `b7aab37b63` | `mkdir /sys/fs/cgroup` EPERM |
| `runtime-view`, `aot-view` | Nov-4 post-ABI `plt` pair | built at `b7aab37b63` | `aot-view` publishes 2 but replaces nothing; `runtime-view` `-95` |

Limits: the two ABI legs are one- and two-line diagnostic loaders, not
committed main, so they identify the cause without qualifying current code;
the refreshed cohort is a retained input, so its pass qualifies that cohort
only. Guest runs took 5.2–11.8 s each. Raw receipts are under
`results/live-scope/current-rungs/retained-control-causes-20261105`. All three
reported failures are retained-input or cohort-ABI mismatches; the remaining
action is refreshing the scoped pair to a kernel at or after `5e741d1bb` and
`66de86a57`, and the entry pair past `4cb207036`.

The Nov-4 row uses `plt-inputs/timing/current` kernels with the Oct-30
`entry_link_source` fixture and a busybox-only workload. It establishes the
rule-ABI classification only: that pair's native image rejects `hex_to_bin`,
so `during.bin` equals `before.bin` and no live-replacement pass is claimed.


## Current-kernel finite AOT view, 2026-11-06

The retained finite LIVEAOT manifest is relinked by tools.aot.build --link-only
against Native kernel 8752fd5b818cd94165a4feae23d3c6a9118397f4,
using the current shared encoder and Kbuild directory. The retained manifest
and its compiled objects are unchanged. The resulting diagnostic AOT image
and configuration are under results/function-current-scoped; no whole-image
Source compilation or campaign acceptance is claimed.

The current-main test rebuilds its observer against that SDK, uses the
current shared loader and initramfs inputs, and observes continuing worker
and peer streams during publication and rollback. Configured BusyBox and
virtio workload comparisons remain enabled. The generated aot-view row in
[the function table](../../../../docs/function-status.md) owns the verdict;
raw output is results/function-current-scoped/aot-view.

This resolves the old scoped-loader ABI mismatch on the finite control.
It does not establish whole-image live replacement. The existing per-scope
container check additionally requires namespaces, ext4, overlayfs and a JIT
ovl_fsync; those features are absent from this diagnostic Native configuration.
Its matching retained function configuration must be refreshed separately.

## Unpadded Native task-view publication, 2026-11-06

Queue job 364 ran runtime-view on current root 497efb408b, kernel 8752fd5b818c and the retained matching Native diagnostic image. The current encoder resolved the former missing startup BTF name and the guest transaction completed. The generated Runtime path row remains failed: the selected continuing worker observed unchanged original hex_to_bin entry instructions instead of the replacement branch. The peer and before/after controls remained unchanged.

The cause was generic task-view publication: bpf_entry_text_location returns a reserved/ftrace slot, and task_view_prepare skipped ordinary unpadded Native entries when that lookup returned zero. The transaction could therefore report publication while retaining only graph leases for that root. This was not a remaining loader-ABI or BTF-name failure.

Kernel c65db3fee removes that reservation requirement for private task-view pages. An unpadded body uses its actual Native entry, preserving an IBT landing pad where present. The private copy receives the existing direct jump and normal view retirement restores the Native mapping; global text patching and its reservations are unchanged. No verifier, compiler or call-path check was added. The existing byte, continuing-worker, peer, output and rollback assertions remain intact. Rebuilt-image KVM qualification follows below.

Queue job 372 rebuilt the existing minimal configuration through the shared Native store on kernel c65db3fee, with FUNCTION_TRACER disabled through Kconfig so original Native entries have no tracing reservation. Queue job 378 then ran the unchanged runtime-view function assertions on root f7d19b5452. The fresh SDK observer is prepared with Kbuild modules_prepare and its recorded release; no cached observer module or extra entry padding supplies this result.

| Generated Runtime path verdict | Raw evidence |
|---|---|
| passed | results/function-runtime-unpadded/kvm; results/function-checks/2026-11-06T192712.702370+0000/ef4a4c8704a48c24.json |

The continuing selected worker observed the original, replacement jump and restored entry. The unselected peer retained original bytes and results through every phase, and the retained BusyBox/virtio workloads matched across publication and rollback. The existing per-copy publication/restoration receipt assertions passed. The prior silent omission of unpadded entries is resolved in the task-view page path.

This remains a finite Source transaction on the diagnostic Native image. It establishes no whole-image runtime closure, global unpadded entry patching, PLT-mode behavior or additional verifier admission. The campaign A/B and full suites retain their separate owners.

Queue job 380 reran aot-entry on root 0d094047e3 with the existing matching Native8752-derived finite AOT image, current shared loader and rebuilt observer. The generated verdict is: prepared-image transaction passed; whole-image live coverage unestablished. The original continuing-worker entry observations, workload comparisons and per-copy publication/restoration assertions passed. Raw output is results/function-current-scoped/aot-entry-current-main; the function receipt is results/function-checks/2026-11-06T193129.169322+0000/71a172660a4ed34b.json. This refreshes the retained prepared-image transaction result and does not establish whole-image live coverage.

Queue job 381 reran aot-view on root 1a749885e2 with the same finite Native8752-derived AOT image and current loader/observer path. Its generated verdict is passed. The continuing selected worker, unselected peer, retained workload comparisons and per-copy publication/restoration assertions passed. Raw output is results/function-current-scoped/aot-view-current-main; receipt results/function-checks/2026-11-06T193329.831720+0000/9707a1e2a0d596e4.json owns the result. This is a scoped prepared-image transaction, not whole-image live coverage.


## Phobos rung-1 producer transaction, 2026-11-08

Job 52 ran repository 51e252669a with the single edit-loop-native tree.
The AOT image is job 47 (main 498967a686, kernel 7dedb6d85); Native and
observer SDK are job 51, kernel 8d31d6752. Linux module .BTF.base relocation
supplies the observer's BTF binding. Every mode recorded the AOT file counts:
verified 5987, trusted 70276, native 485. These include exported copies and
are not a new six-number measurement.

Runtime-view, aot-entry and aot-view each passed one complete resident
A-export transaction: 19520 entries published and restored, 4941 verified
and 15012 trusted programs loaded, publication/restoration errors zero.
The intake recorded 1650 retired init entries and six unexported input
records; the latter stay native. The transaction also retains private roots
that do not own publication sites. All per-copy source metadata and actual
publication placements were compared to the prepared transaction.

Continuing workers observed original, selected and restored hex_to_bin
entry bytes and all byte inputs; scoped peers retained original bytes and
results. BusyBox and virtio stdout/stderr agreed before, during and after.
Removing the test's PCID/LA57 override restored the producer's host CPU
features; overriding them had faulted at CR3 writes in the prior attempt.

This establishes configured exported-corpus publication and rollback, with
execution observations along those workloads. It does not execute every
kernel path, establish arbitrary caller/ABI/lifetime correctness, prove
M9 defect attribution or replace the filesystem/container per-scope check.
The separate trampoline control passed all behavior assertions (including
two-word returns, observer composition, sleeping body leases and original
NOP bytes) but its wrapper failed unloading the module before asynchronous
program references drained. That cleanup is being corrected and rerun.

## Phobos rung-1 A/B function receipts, 2026-11-08

Job 56 updated the single persistent tree through export, aot and boot on
repository aff398617d and kernel 8d31d6752. The AOT image and Native object
are from that same tree state. File counts are verified 5988, trusted 70284,
native 484, including exported copies; these are not six-number measurements.
The joined export receipt retains five failed object records: trace_probe_cleanup,
early_init_intel (recursive do_clear_cpu_cap), split_page,
bpf_fd_array_map_clear and array_map_free_internal_structs. The other four
records report 300 seconds without loader CPU progress. Those functions stay
native; A continues and B consumes the exported manifest.

Job 57, repository 3ac3d6315c, passed the existing rung-1 A function_check
through the locked incremental aot target. This reuses completed job-56 A
loads rather than claiming a fresh reload. Job 59, repository 06469bc81a,
passed the existing rung-1 B function_check under the same tree lock:
configured BusyBox and virtio outputs agree between Native and AOT.
Portable pytest receipts retain their phases and add counts, the complete
export receipt and the producer state as observations. The function-table
configuration now selects these receipts over the archived Native49/AOT51
cohort; that historical record remains available.

Job 58 stopped before guest launch because test_rung.py evaluated
recipe['inputs'] even with aot_image already present. The experiment recipe
now supplies inputs and the unchanged generated boot workload. The tool-side
setdefault default-expression issue is left with the maintainer. This result
establishes these configured A/B checks, not execution of every compiled body
or the filesystem/container scope row.
