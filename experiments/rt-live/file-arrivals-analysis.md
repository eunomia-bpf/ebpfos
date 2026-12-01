# Scoped file/pipe arrivals through the common source and link pipeline

Raw: `results/rt-file-arrivals-20261018-01/`.

Twenty previously own-body-admitted memory/file functions without a committed
link record were selected from WK's retained verdict tables. The shared
`python3 tools/rt.py source` command rebuilds, verifies and offers this cut;
its named batch interface links every emitted candidate. No whole-image batch
runs. A generic source-image correction restores19 complete-load admissions
and produces three new real-entry links: `folio_mark_dirty_lock`, `pipe_lock`
and `pipe_unlock`. Their scoped sequence is3→0→3→0 with15 matching entry-word
checks and five compiled workload windows equal to separately booted native.
[Intake](../../archive/experiments/rt-live/file-arrivals-data/intake.csv), [checked named receipts](../../archive/experiments/rt-live/file-arrivals-data/live/functions.csv),
[workloads](../../archive/experiments/rt-live/file-arrivals-data/live/named-workload.csv).

The controlled final workload uses ordinary file, descriptor-alias, mapping,
pipe, memfd/seal and page-crossing vmsplice syscalls under BusyBox. Each of its
six native/compiled windows has424 deterministic checks,2,544 total. Counters
record32 real-entry calls each to `pipe_lock` and `pipe_unlock`,64 combined.
`folio_mark_dirty_lock` is linked but has zero observed calls. The two pipe
functions are exercised through Linux's existing vmsplice callers, not a BPF
test entry. No timing study runs; individual per-call medians/tails remain
unmeasured. [Checks](../../archive/experiments/rt-live/file-arrivals-data/checks.csv), [calls](../../archive/experiments/rt-live/file-arrivals-data/live/call-counts.csv),
[cost scope](../../archive/experiments/rt-live/file-arrivals-data/per-call-cost.csv).

## Generic repair and remaining refusals

The initial scoped KVM admission stops all19 compiled objects before verifier
instruction processing: retained inline KOperation IDs still name the source
image, while later lowering has populated the module binding table for the
execution image. For example, source ID41264 means the existing
`bpf_ebpfos_kop_ud2_terminal`; execution-image ID41264 names
`bpf_ebpfos_kop_percpu_add32`. The initial raw failure says that41264 is not
registered as a KOperation for that call. Aligning after lowering is too late:
the source-ID/name relation has already been replaced.

The source-list front end now accepts `--source-btf` for retained bitcode and
runs the existing `image-link-allocated` before lowering. It resolves the
original bindings while their names still correspond, checks the existing
source/target prototypes, and then emits current-image coordinates. Configured
C input already targets the current image and skips this retained-IR step.
The20 original source hashes are unchanged across the before/after runs;
19 complete loads advance0→19, with no lost admission in this cut. One function,
`pipe_clear_nowait`, retains its assembly-requirements stop. No new KOperation,
kernel registration, verifier rule/budget, alternate JIT or bytecode-hiding
rewrite is introduced. This is the existing typed image linker used at the
correct stage. [Source pipeline](../../runtime/SOURCE.md).

All19 admissions are offered to entry preparation. Three emit;16 retain their
reasons: five logical argument layouts, four register-ABI/source-layout limits,
three nonscalar return contracts, two omitted native formals, one argument
contract, and one unestablished destructive-dispatch target set. These remain
entry checks/runtime refusals; admission alone does not authorize linking.
The live named catalog's generic refusal is retained alongside the earlier
precise preparation reason. No native fallback is credited as compiled work.
[Every refusal](../../archive/experiments/rt-live/file-arrivals-data/entry-refusals.csv),
[classes](../../archive/experiments/rt-live/file-arrivals-data/entry-classes.csv).

## Workload failure and diagnostic export

The first file/pipe workload passes the named switch but records zero sampled
calls. Reading Linux's callers identifies vmsplice as a path through the pipe
helpers. Adding it exposes one compiled workload failure; the old batch shell
exits PID1 on that failure, producing a panic before exporting the failing
checks. That failure remains unattributed: the available serial evidence does
not establish which check failed or which replacement, if any, caused it.

A first attempt to repair the launch script has a missing closing shell branch;
its failed compiled guest is retained too. The corrected common launcher is
syntax-checked, stops issuing requests after a workload failure, closes the
request stream, waits for native restoration, and lets PID1 export diagnostics.
An unchanged-code diagnostic rerun passes. The vmsplice fixture had also
assumed one full return despite a one-page pipe. The final fixture forces a
page crossing, checks the actual128-byte completed prefix, drains it, and
submits/drains the129-byte suffix. Native and compiled runs agree throughout.
This removes the short-I/O assumption; it does not retroactively prove the
cause of the earlier unexported failure.

A separate deliberate child exit7 checks the reporting repair in KVM: the
native baseline passes, the compiled workload stops after the first switch,
all three bindings restore, all six shutdown/active entry checks match, and
the complete raw export records both workload status7 and controller status0.
The shared reader correctly rejects this incomplete/failing workload rather
than awarding cohort credit. This is a workload-exit control, not an injected
component error or a general rollback proof.
[Failure-export control](../../archive/experiments/rt-live/file-arrivals-data/failure-export.csv).

## Scope, headline and retention

The source/link runs use LLVM/Clang18.1.3, captured compiler/entry tools and
current-image field authority. Fourteen KVM starts retain all serial streams:
two scoped admission boots and six native/compiled pairs. Two compiled starts
are incomplete as described above; the remaining twelve exports are retained.
The execution/native oracle image is the same separately booted L1-capable
Linux7.1.8#6, SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`,
with four vCPUs,2GiB runtime guests and TSC readbacks. It is not a new pristine
upstream image. The two admission guests use the scoped verifier's configured
memory setting; the inherited1,000,000-instruction and2,048-subprogram limits
are unchanged. The native arm loads no target programs.

The committed WK reference has3,293 linked names; this disjoint3-name cohort
makes the deduplicated evidence union **3,296**, RT gain3. This is not3,296
simultaneous activations. Two newly linked functions have positive execution
witnesses; one is unobserved. The shared checked-cohort reader accepts the
same CSV schema and WK's collector now discovers RT named source cohorts at
`*-data/live`, so publication does not wait on another workstream's run.
[Headline](../../archive/experiments/rt-live/file-arrivals-data/headline.csv).

Linux pipe/page-cache layouts, ownership and locking stay in place. This step
adds no per-call selection operation, but establishes no zero-overhead claim.
Independent entry journals and retained old-code leases are not a complete
module-wide quiescence/retirement proof. Per-process distinct stateful
algorithms, joint data/effect rollback and migration remain open; PoCs5/6 stay
unaccepted and their closed timebox is not reopened. Exact inputs, actual
before/final binaries, rejected objects and all raw outputs are archived before
expanded copies retire. Images are borrowed in place; no whole canonical tree
is copied.


## Retirement after publication

After verified step `0698c9d66` was pushed, the one RT build and seven expanded
raw directories were removed:3,985 files and231,989,248 summed allocated path
bytes (not a measurement of net freed space). No RT build trees remain. The
two checked archives stay under the raw run root; borrowed execution images
and other workstreams' files remain in place.

Post-deletion readback reproduces every evidence CSV from `outputs.zip`,
recovers the actual workload binaries and original source-image input, and
checks both unchanged archive hashes. The common collector again rejects the
intentional exit7 workload. All14 serial streams, including the two incomplete
compiled starts, remain readable. [Archive inventory](../../archive/experiments/rt-live/file-arrivals-data/archives.csv),
[retirement](../../archive/experiments/rt-live/file-arrivals-data/retirement.csv),
[readback](../../archive/experiments/rt-live/file-arrivals-data/archive-readback.csv).
