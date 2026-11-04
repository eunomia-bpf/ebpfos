# Restore name-only source discovery without a source symlink

The public runtime entry point now discovers original configured C by function
name even when a restored build lost or repointed `build/source`. Discovery and
header replay share the existing Kbuild absolute-C/relative-object root resolver.
There is no per-function source manifest, new verifier permission or component
call-path operation.

The same five-name memory cut previously refused **5/5 at source intake** through
`--functions-file`. It now discovers and compiles **5/5**, with **4 complete
admissions**. These are the same four admissions reached by the preceding
hand-written manifest: **new admissions relative to that step 0, new linked names
0, existing runtime exports 2, per-call cost unmeasured**. The real
`current->mm` ownership boundary remains. Full PoCs 5/6 remain unaccepted.
[Source outcomes](../../archive/experiments/rt-live/named-source-20261019-01-data/sources.csv),
[summary](../../archive/experiments/rt-live/named-source-20261019-01-data/summary.csv).

## One named interface, one saved-root rule

The selected names are `__vm_munmap`, `vm_munmap`, `__x64_sys_munmap`,
`__x64_sys_mmap` and `ksys_mmap_pgoff`. Both arms invoke the unchanged public
command shape:

```sh
python3 tools/rt.py source --functions-file NAMES --native-build BUILD \
  --source-tree SOURCE --component-closure --through prepare [recorded options]
```

Neither command supplies `--manifest`. The native archive identifies each
original translation unit, including syscall definitions from headers. The
retained three original native objects serve only as that ownership index;
they are never loaded as replacements. Their existing `.cmd` recipes and the
selected original C files enter the ordinary source pipeline. A scoped thin
archive contains precisely those three objects, not a whole-image compilation
or admission batch. [Index inputs](../../archive/experiments/rt-live/named-source-20261019-01-data/native-archive-inputs.csv),
[automatically generated selection](../../archive/experiments/rt-live/named-source-20261019-01-data/selection.csv).

The old discovery code resolved every source declaration against the nonexistent
`BUILD/source` path. All five therefore reported `no configured C source recipe`
and started no guest. The repair uses the same saved Kbuild source/object pair
as actual compilation. Source-only historical recipes retain their existing
source anchor. Missing definitions, ambiguous ownership, strong-over-weak
selection, missing configured recipes and missing selected C remain refusals.
Generated configuration stays in the saved build. No inferred field trust,
reference, writable lifetime or layout exemption follows from source discovery.

The regression compiles a real C object and builds a real thin archive. Both
missing-link and misleading-link cases fail under the old resolver and pass
under the repair. All 36 selected source/discovery/version/provider controls
pass. An initial host fixture incorrectly used a regular archive despite the
Linux thin-archive input shape; two resulting host failures preceded its repair.
An initial broader test invocation named two nonexistent modules; its complete
output is retained and the corrected four-module selection passes. Neither host
setup receives KVM or admission credit.

## Real admission and the preserved ownership boundary

Two actual KVM admission boots compile all five originals and admit four.
`__vm_munmap` still loads `current->mm` as `untrusted_ptr_mm_struct` and refuses
at native `__mmap_lock_do_trace_start_locking`: `R1 must be referenced or trusted`.
The stock trusted-field schemas do not establish `task_struct::mm` lifetime.
Adding a trust annotation or dropping the trace branch would not repair that
contract, so neither is done.

`ksys_mmap_pgoff` still refuses its standalone entry with
`emit: native_register_limit`; its checked original body remains inside the mmap
caller graph. `vm_munmap` still lacks a supported per-task syscall entry despite
having an actual native body. These are not missing-body coverage credits.
The new named front door changes none of those safety decisions.

## Shared switch, failure rollback and concurrent applications

The resulting two-export catalog enters `tools/rt.py run` with the retained
original/eager memory-policy views. A require-all request for all five names
returns ECANCELED with no applied members. Active bindings, candidate/version
identities, history depth 2, known selection and clear recovery state remain
unchanged. The two valid syscall exports also remain unapplied in that failed
upgrade. [Every refusal](../../archive/experiments/rt-live/named-source-20261019-01-data/upgrade-refusals.csv),
[shared command journal](../../archive/experiments/rt-live/named-source-20261019-01-data/live/named-commands.csv).

Fresh whole-component views are then linked after worker launch and offered to
two persistent SQLite process groups. Both guests use the same 67,268,608-byte
read-only inode within their own guest. Both versions run at the ordinary mmap
and munmap syscall entries through existing CLI/loader callers. The controller
unlinks, commits and retires producer handles before releasing application work;
receiver leases keep the graphs alive. Native Linux runs in a separate guest.

The pair passes **20 CLI batches / 1,080 query results**, 64 compatibility checks,
36 unmap checks, 64 failed-open/retry checks, eight worker offer/trial records,
four exact stdout/hash comparisons, and ten positively overlapping application
windows. The compiled guest records **1,208 compiled calls**, including **1,136
CLI/loader calls**, through both exports, both groups and actual versions 4/5.
Prepared-but-unselected version 3 receives no application credit. Final join
drains the owned process tree and all ten program-ID lookups return ENOENT.
This observes reference release, not physical JIT-page reclamation.
[Application checks](../../archive/experiments/rt-live/named-source-20261019-01-data/checks.csv),
[entry attribution](../../archive/experiments/rt-live/named-source-20261019-01-data/entry-attribution.csv),
[lifetimes](../../archive/experiments/rt-live/named-source-20261019-01-data/lifetimes.csv).

There are **four KVM boots total**. No new price or per-call timing study is
performed. The earlier bounded 4.88%/5.37% application benefit remains a separate
cohort. Native lower VM code still supplies mutable representation, locking,
ownership, callbacks and final-reference handling. Worker selection remains a
cooperative cold boundary. Layout migration, arbitrary in-flight quiescence,
joint shared-write inversion and two independent compiled mutable algorithms
remain unaccepted. [Boot census](../../archive/experiments/rt-live/named-source-20261019-01-data/boots.csv).

## Identity and replay

Raw: `results/rt-named-source-20261019-01/`. The image stays SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`,
Linux 7.1.8/kernel `28f4a530b0`, FILE_LOCKING=y, CONFIG_NET=n. The unchanged
inherited 2,048-subprogram ceiling differs from upstream 256. LLVM/Clang 18.1.3
compiler binaries remain from frozen `9155326fe`; the exercised before framework
is the preceding memory-writer source snapshot. After overlays only named-source
discovery, the shared saved-root helper and the new host regression. Consumed
compiler SDK headers remain kernel `3280041e0`, separately from the image.
Controller, applications, managers, eager graph and entry tools are retained
matching-image inputs. No kernel/gitlink, native registration, verifier, JIT,
budget or KOperation change occurs. Exact identities are retained in the raw
receipts and checked input archive.

```sh
python3 experiments/rt-live/named-source/analyze.py \
  --raw results/rt-named-source-20261019-01 --out /tmp/rt-named-source-readback
```

The input/output bundles retain actual source, compiler/SDK, native ownership
index, images, programs, applications, setup failures and all successful outputs.
CSV replay uses no guest or compiler. Each committed CSV is below 1 MB.

Landed runtime/evidence: `2bbadc11c`. After push, retired 18,968
own regular files/34 symlinks (430,039,186 logical bytes).
All 22 core CSVs reproduce exactly from SHA/CRC-checked outputs.zip before and
after deletion with zero new compiler/KVM calls. Input/output bundles remain;
two RT roots remain, each below 3GB. The largest inactive RT output archive,
prior memory-writer outputs.zip (5,812,965 bytes), was
also retired after 24 exact core CSV readbacks. Its inputs.zip,analysis and
extract remain; complete prior raw-output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/named-source-20261019-01-data/retirement.csv).

On subsequent copied-journal lease repair `346d12a52`, this run's pushed
outputs.zip (1,727,687 bytes), the largest inactive RT
output archive, was retired after 22 core CSVs reproduced byte-for-byte. The
analysis,extract and inputs.zip remain; earlier full-output replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/owner-alias-20261019-01-data/retirement.csv).
