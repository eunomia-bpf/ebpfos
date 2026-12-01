# Unused-input repair and the remaining completed-census arrivals

Raw: `results/rt-unused-marker-20261018-01/`.

The preceding [full-gap run](gap-analysis.md) prepared all1,453 frozen
unlinked complete-load offers and linked42 together. Its checked union grew
3,322→3,326→3,339→3,364;14 concurrent P/SC arrivals made3,378. This step
follows the [later45-entry batch](latest-arrivals-analysis.md),which raises
the checked union to3,380. A fresh join of the completed census
finds45 more complete-load admissions outside both that union and the frozen
gap attempts. The later batch materializes all45 source units and owning writer tables
through `tools/rt.py intake`,then uses `compile` and `batch --interface named`.
No module,previous-failure or missing-site filter removes an offer before its
actual preparation. This is linking existing admissions,not another image
compiler/verifier census.

The largest frozen refusal class is233 emitted argument-zero contracts. Most
carry real incoming-object requirements:typed program objects behind native
void pointers,or larger array extents than the native input contract. Body
admission does not establish those caller obligations. The generic existing
unused-pointer ABI has one safe uncovered case:the compiler's own inferred
nonnull marker prevented erasure even when the argument has no executable
uses. Accept that marker only in this proved unused case. The existing logical
source/declaration checks,zero-word physical ABI and preservation of
argument-producing effects remain. Used pointers retain the marker and refuse
the same transformation. No verifier rule,budget,context permission or
KOperation changes.

The paired scope contains all233 class members plus all171 prior emissions:
404 identical original units. Both arms use the same frozen tools except the
freshly built argument pass. Only `hid_parser_reserved` changes its load
object;336 other completed load objects remain byte-identical,and67 roots
retain the same compiler refusal.
This is a safe subclass repair,not a fix for all233 contracts.

The source pipeline initially crashed on missing loader records despite both
KVM guests completing. The raw streams show `Killed` without a JSON/verifier
triplet for several bitmap loaders;this is not a verifier rejection or a
proved OOM cause. The shared source stage now retries only missing IDs in
individual guests at the same4 vCPUs/4GiB and unchanged limits. A still-missing
record stays `measurement_incomplete`,gets no admission and cannot reach entry
preparation. Both initial partial attempts,repeat batch attempts and successful retry
records are retained. Across the paired final scopes,all337 loader records
are complete in each arm:336 complete-object admissions and1 refusal,with
67 earlier compiler stops. Both initial partial batches lose bitmap loader
records;16 individual retry guests recover the missing final attempts. The
new source-offer check also distinguishes WK's own-body `admitted` flag from
`load_verification=admitted`:a refused helper cannot create a complete-load
offer. The actual census has79 such roots;the host control now uses that
real flag combination. Three host controls check authority-sensitive load deduplication,
source/lowered writer retention,and missing/recovered/incomplete records.

The argument suite passes26 positive and39 excluded cases,plus its extraction,
logical linking,caller effects and repeat checks. The new cases accept the
unused marker and retain the live-pointer refusal. Initial suite stops also
reproduce with the before plugin:LLVM bitcode containers differ despite equal
complete canonical IR,and the checked required-memory input of
`indexed_forward` remains a16-byte typed input rather than an optional scalar
packet. The controls now compare full canonical IR excluding only ModuleID
and require that exact retained extent. The before-plugin suite passes with
only the new unused-marker case expected to remain excluded. Host controls
alone supply no admission or execution credit.

The target is the preceding run's L1-capable Linux7.1.8#6 image,
bzImage SHA256`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`;
source bindings use WK runtime358 BTF. Compiler and entry tools are LLVM18.1.3.
Native Linux boots separately as the oracle. Runtime probes and new timing
studies are disabled;calls,individual differentials and per-call prices stay
unmeasured. Named receipts check publication,unlink,rollback and final native
entry bytes plus deterministic workload equality. They do not establish
whole-image simultaneous activation,arbitrary in-flight retirement,joint
state/effect rollback or different stateful per-process implementations.
PoCs5/6 remain unaccepted.


Both arms emit the same111 entries;the unused-marker repair adds only
`hid_parser_reserved`,with no paired admission or entry loss. All112 emissions
are offered through one `tools/rt.py batch --interface named` invocation.
The shared service links38 together,unlinks them,restores them via rollback,
and restores native bytes. The checked union becomes **3,380→3,381**,with only
the repaired HID entry new. All190 entry-byte checks and3,216 deterministic
workload checks match the separately booted native oracle. A body cannot be
credited with an individual executed differential merely because the workload
matches. [Paired stages](../../archive/experiments/rt-live/unused-marker-data/stages.csv),
[changed object](../../archive/experiments/rt-live/unused-marker-data/changed.csv),
[all404 final outcomes](../../archive/experiments/rt-live/unused-marker-data/outcomes.csv),
[all366 refusal classes](../../archive/experiments/rt-live/unused-marker-data/refusal-classes.csv),
[headline](../../archive/experiments/rt-live/unused-marker-data/headline.csv),
[38 checked bindings](../../archive/experiments/rt-live/unused-marker-data/live/functions.csv).

The leading current preparation refusal is224 incoming argument-zero
contracts. The fresh recipe retains60 native-boundary compiler stops,
7 assembly-requirement stops and1 complete-load BTF refusal. Among112 emitted
entries,the fresh native-entry load/link retains71 program-load and3 cold-link
refusals. None is promoted into a binding. All171 old emissions were included
as regressions,but recompilation with the current recipe emits111 entries
before the new rule;this is not a recovery of every historical emission.
Only the paired before/after recipe isolates the new rule. Historical checked
links remain scoped to their actual earlier inputs and contexts.

The later45 batch was pushed as `38755c98a` before removing2,028 expanded
files/19,587,072 summed allocated path bytes;archive replay reproduces every
shared report table after deletion. This is not measured net disk reclamation.
[Earlier-batch retirement](../../archive/experiments/rt-live/latest-arrivals-data/retirement.csv). The remaining
active RT build stays below3GiB and will retire after this step's analysis,
CSVs and CRC-checked archives are pushed.

The20 actual admission boots retain1,333 complete loader triplets across
initial attempts,repeated batch attempts and individual retries;this is not
1,333 distinct admitted functions. [Every attempt](../../archive/experiments/rt-live/unused-marker-data/admission-attempts.csv).
The common coverage reader confirms3,381 names after both batches,with299
scheduler,198 VFS and165 BusyBox members;witness counts stay unchanged.
[Union readback](../../archive/experiments/rt-live/unused-marker-data/current-union.csv).

Exact tools,source units,terminal objects,authority,host controls and framework
sources are archived in `results/rt-unused-marker-20261018-01/inputs.zip`
(19,056 members) and `outputs.zip` (40,720 members). Every member passes CRC
readback;[sizes and SHA256 values](../../archive/experiments/rt-live/unused-marker-data/archives.csv) are retained.
The two separate arrivals archives were already checked and pushed with their
analysis. No foreign or canonical build/raw inputs are retirement targets.


After `7fbcbb4a0` pushed the repair and complete evidence,retirement removes
59,772 expanded files/1,881,366,528 summed allocated path bytes,not measured
net reclaimed space. Both archive SHA256 values remain unchanged. Shared
report replay from the archives reproduces all18 generated CSVs after deletion;
all22 admission/runtime serial streams remain readable. The checked3,381-name
union is unchanged. [Retirement receipt](../../archive/experiments/rt-live/unused-marker-data/retirement.csv).
Remaining RT build trees:0. Canonical images and other workstreams' inputs stay in
place.
