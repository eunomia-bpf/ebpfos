# One transaction reader for named global and task sessions (2026-10-18)

`run` now reads the actual staged request list and checks every reply through
`runtime/link/transactions.py`, the same reader used by `batch`. It checks command
multiplicity, exact expected errors, logical binding history across same-name
updates, rollback, unchanged selection after refusals, and completed child
draining before a successful `exec` receipt. Duplicate active names/bindings
refuse. Plan-specific field/output comparisons remain additional checks. The
requests are exported with the raw receipts, so `check` needs no surviving
build tree. A missing request receipt cannot establish transaction history.
These are checks on settled transactions; pending/uncertain recovery receipts
remain refusals to give a complete-run result, not a new recovery proof.
[Shared command](../rt-component-runtime/README.md).

The task controller additionally aligns absent-symbol unlink with the global
interface: an absent BTF native function reports `missing_native_entry`,
errno-2, rather than `not_owned`. Existing unowned names remain no-ops.
`sync_file_range2` illustrates the distinction: its BTF record exists but its
candidate fails the existing cold entry check, so unlink remains `not_owned`.
The real current-image load, ABI, execution-context and publication checks are
unchanged. No verifier, kernel, budget, native-boundary or call-path change.

## KVM results

Raw is `results/rt-shared-readback-20261018-01/`. Four boot exports retain one
before and one final native/compiled pair. Both boot the retained L1-capable
Linux7.1.8#6 image separately; the native arm publishes no target. Image SHA256
is `3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`.
Each guest uses KVM, four vCPUs,2GiB and TSC before/after readbacks. The cold
adapters and ordinary syscall workload use Ubuntu Clang18.1.3 with the retained
SDK/libbpf. Candidates are unchanged Linux-derived objects and authority tables
from the previous named-catalog run, loaded and verified on this image again.
No source algorithm is newly claimed in this step.

Two concurrent task groups each select31 exports. Each issues16 commands:
link, workload, absent-name unlink/status, mmap refresh, workload, missing and
wrong-export catalogs, rollback, workload, mmap unlink, workload, rollback,
workload, initial rollback and workload. All six workload windows per group
use ordinary syscalls and one shared file inode through descriptor/mapping
aliases. The eager/demand mmap policy changes, restores, becomes native, and
restores again while the active count follows31→31→30→31→0. All12 final file
outputs match their native counterparts:1,104 checks per arm,2,208 combined.
Both final controller exits succeed and all histories end native at depth0.
[Arms](../../archive/experiments/rt-live/shared-readback-data/arms.csv), [commands](../../archive/experiments/rt-live/shared-readback-data/commands.csv),
[binding history](../../archive/experiments/rt-live/shared-readback-data/bindings.csv), and
[checks](../../archive/experiments/rt-live/shared-readback-data/checks.csv).

The pre-fix compiled boot completes the same workload but incorrectly returns
`not_owned`,errno0 for an absent-symbol unlink in both groups. The final boot
returns `missing_native_entry`,errno-2 and `partial:true`, preserving all31
bindings and rollback history. Missing catalogs still return top-level errno-2;
a real object with the wrong named export still returns per-name errno-91.
Neither changes a selected version. [Refusals](../../archive/experiments/rt-live/shared-readback-data/refusals.csv).

A host-only replay control changes one restored mmap candidate in the final
receipt while preserving names and actual workload outputs. The previous plan
reader accepts it; the new common reader rejects the wrong logical version.
This mutated transcript is a diagnostic, not altered KVM evidence. Fifteen
host controls cover ordinary protocol/differential failures, logical rollback,
task candidate index0, child drain, duplicate names/bindings and truncated
transcripts. The common reader also accepts both14-command global histories
from the preceding archived KVM run; that is receipt readback, not new guest
execution. [Reader control](../../archive/experiments/rt-live/shared-readback-data/reader-control.csv) and
[global readback](../../archive/experiments/rt-live/shared-readback-data/global-readback.csv).

The first host staging attempt referenced a retired absolute path inside the
bad-export catalog and stopped before starting a guest; it was restored from
the retained archive before the before/final runs. The first headline extractor
also incorrectly looked for an `emitted` status in own-admission CSVs, yielding0;
that diagnostic is retained. The corrected headline uses WK's committed
`linked-coverage/functions.csv`, frozen at commit000585556. Its whole-image
union is3,292, scheduler296, BusyBox163; RT gain0. It is metadata from multiple
runs, not3,292 simultaneous activations. No whole-image batch ran.

## Compatibility and limits

The workload retains Linux file/page-cache layouts and synchronization. Both
versions use the same `flock` protocol and independent byte regions, hold live
file/mapping aliases until their readers finish, rendezvous before peer
inspection, and drain child processes outside the call path. The checks cover
mapped/read/write visibility and PTE policy on this bounded shared graph.
They do not establish arbitrary aliases, worker/IRQ callbacks, all lock orders,
layout migration, physical retirement, process-death recovery or effect undo.
Code rollback preserves completed writes; it does not restore an earlier file
snapshot. The two policies remain same-source specializations. PoCs5/6 and the
conflicting-policy usefulness result remain unaccepted; their closed acceptance
timebox is not reopened.

31 selected bindings per group are not31 newly witnessed executions. PTE policy
provides direct workload evidence for the changed mmap body. There are no new
counter or timing samples; per-name median/tail costs stay unavailable in
[the cost extract](../../archive/experiments/rt-live/shared-readback-data/per-call-cost.csv). The archived source,
plans, exact objects/cold binaries and all raw outputs remain untracked;
analysis and small CSVs are committed before expanded copies retire.

## Publication and retirement

The framework change landed in `897f27bc0`. After its analysis and extracts
reached `origin/main`, this workstream removed2,440 expanded files from five owned
paths:63,279,368 logical bytes,70,471,680 summed path-allocated bytes. These
are inventory counts, not net freed-space measurements. No RT build tree
remains. Exact candidates, cold binaries, source and plans stay in the checked
input ZIP; all four boot exports and initial diagnostics stay in the output
ZIP. Shared images and other workstreams' files were untouched.

Both archives passed CRC and unchanged-SHA checks after deletion. A temporary
readback from the output ZIP ran the actual shared `check` implementation with
only exported requests/results:12 differentials,2,208 syscall workload checks,
two16-command histories ending native at depth0, and both absent-symbol
refusals still pass. No guest ran during this replay. [Archive inventory](../../archive/experiments/rt-live/shared-readback-data/archives.csv),
[removal](../../archive/experiments/rt-live/shared-readback-data/retirement.csv), [remaining builds](../../archive/experiments/rt-live/shared-readback-data/remaining-builds.csv)
and [post-retirement readback](../../archive/experiments/rt-live/shared-readback-data/post-retirement-readback.csv).
