# Complete memory-policy views: measured benefit and the original-writer frontier

Both real mmap/munmap exports are now priced together as one per-process
component. Two concurrent groups run the unchanged packaged SQLite3.45.1 CLI
against the same immutable database. Selecting eager mmap for scans and original
mmap for indexed lookups finishes **4.51% and 5.40% sooner than the fastest tested
uniform assignment** in two independently loaded, probe-free repetitions.
Eight KVM boots pass the scoped checks. **Actual exports 2; new linked names 0;
per-call cost unmeasured; full PoCs 5/6 remain unaccepted.**

Raw: `results/rt-memory-source-20261019-01/`. The common `tools/rt.py source`
and `tools/rt.py run` commands perform source compilation, actual-image load,
named task selection, workload differentials and rollback. This is a two-helper
source cut and two-export runtime component, not a whole-image batch. There is no
new runner, compiler rule, registration, KOperation, verifier change or kernel change.
The small added reader delegates workload validation to the existing CLI/task
readers; it also checks the retained source failures and active-upgrade refusal.

| Probe-free repetition | Mixed median | Fastest uniform median | Reduction | Paired 95% interval, mixed/uniform | Mixed wins |
|---|---:|---:|---:|---:|---:|
|1|40.630ms|42.548ms, original|4.509%|0.9457–0.9710|26/32|
|2|39.742ms|42.008ms, original|5.396%|0.9269–0.9627|27/32|

All six mixed/native, original, eager paired intervals are below parity. All five
assignments, including reverse placement, remain in [the comparisons](../../archive/experiments/rt-live/memory-source-20261019-01-data/comparisons.csv)
and [every paired window](../../archive/experiments/rt-live/memory-source-20261019-01-data/pairs.csv).
Tail losses remain: worst mixed/original 3.202x/9.444x; worst mixed/native 2.388x/9.638x.
The second repetition even loses one mixed/eager block (2.081x). No trimming,
rerun or no-loss claim. The results concern this declared policy catalogue and
workload, not every possible global algorithm.

The workload is unchanged from the earlier packaged-CLI comparison: eight
fresh-connection scans versus 100 fresh-connection indexed lookups per batch,
32 rotating blocks, CPU1/2 assignments swapped each block. The full
mmap/munmap component replaces the earlier one-export price. The current
FILE_LOCKING=y image differs from that earlier image, so the difference between
7.05%/7.35% and these numbers is not an isolated component-overhead estimate.
Each price includes process creation, loader/CLI work, queries, validation, waiting
and result export; it excludes cold compilation/loading/selection and hashing.
Observed calls are counted in a separate unpriced run. Native Linux runs in
separate guests. This adds application-usefulness evidence, not a per-call timing
study. [Prices and tails](../../archive/experiments/rt-live/memory-source-20261019-01-data/application-distributions.csv).

The six workload boots pass 1,300 CLI batches, 70,200 query results, 192 existing
compatibility checks, 108 unmap checks and 12 exact stdout/hash comparisons.
Every one of 650 job pairs overlaps. Both groups see the same 67,268,608-byte
immutable database inode; the complete database hash stays equal. Old aliases
survive switching; zero-length and unaligned unmaps return native errors, and
middle-page unmaps preserve both neighboring aliases. The observed pair has
**1,204 actual compiled entries: 746 mmap/458 munmap**, including 1,136 calls in
actual CLI descendants. Each export is witnessed in both groups and versions.
[Counts](../../archive/experiments/rt-live/memory-source-20261019-01-data/acceptance.csv),
[entry attribution](../../archive/experiments/rt-live/memory-source-20261019-01-data/entry-attribution.csv),
[unmap state](../../archive/experiments/rt-live/memory-source-20261019-01-data/unmap-state.csv).

Before that observed workload, the interface tries to expand the already-active
two-export view with original `__vm_munmap` and `ksys_mmap_pgoff`. The complete
four-name offer refuses (-ECANCELED): both helpers are
not_verified_current_image, and both otherwise-valid new candidates are marked
component_incomplete/unapplied. The previous bindings, candidate identities,
versions, history depth 2, known selection and clear recovery state remain exactly
equal. The subsequent workload executes those previous views; two ordinary
rollbacks finish with no active bindings and history 0. This checks atomic refusal
while a useful component is resident, not just refusal from native/empty state.
[Per-member refusals](../../archive/experiments/rt-live/memory-source-20261019-01-data/upgrade-refusals.csv),
[state before and after](../../archive/experiments/rt-live/memory-source-20261019-01-data/upgrade-state.csv).

## The source failure was a real layout mismatch

The previous source replay used the retained SC tree's header with 176
`task_struct` members; the actual image has 178. Both records are 2368 bytes:
the image's existing `ebpfos_syscalls` and `ebpfos_task_view` occupy former tail
padding. Equal sizeof did not establish a matching source type. Rebuilding only
the current GS/binding plugins still refuses the stale source, in both own-body
and retained direct-closure inputs. The existing check was correct.

Using the exact retained image source tree with the image's recorded generated
configuration clears this source mismatch. `mm/vma.c` and `mm/mmap.c` bytes are
identical in both trees; the scheduler header differs. In the matched fresh
source pair, compiled helpers rise **1→2**: `ksys_mmap_pgoff` already compiled;
`__vm_munmap` newly compiles. Complete source/image task layouts now match 178/178.
The existing checked current-task read producer binds; the initializer/storage
obligation remains refused and grants no writable storage. Nine existing
positive/negative producer controls pass. No prefix-layout exemption, forged
pointer trust, initializer waiver or new producer is introduced.
[Source outcomes](../../archive/experiments/rt-live/memory-source-20261019-01-data/source-outcomes.csv),
[layout diagnostic](../../archive/experiments/rt-live/memory-source-20261019-01-data/header-bindings.csv),
[unchanged original C](../../archive/experiments/rt-live/memory-source-20261019-01-data/source-comparison.csv),
[controls](../../archive/experiments/rt-live/memory-source-20261019-01-data/host-controls.csv).

Admission still gains **0**. Two actual source-load guests stop in libbpf before
stock verifier instruction analysis: the old-source mmap helper lacks
`fget`; the corrected source also exposes
`__mmap_lock_do_trace_start_locking` for `__vm_munmap`. Reading all imports of
both emitted objects through the existing shared import selector finds seven:
three have selectable checked declarations, two lack checked declarations
(`fget`, the trace helper), and two checked packet providers are absent from this
image (`do_vmi_munmap`,`vm_mmap_pgoff`). This selector is diagnostic only; it
registers nothing and confers no admission. The next source step is this complete
seven-import boundary class, then the actual pointer/reference obligations.
WK's different open-boundary image already reports ownership failures for both
helpers; clearing imports here is not predicted to establish ownership. The
per-task substrate's syscall-table-only routing also remains an independent
later blocker. [Whole import class](../../archive/experiments/rt-live/memory-source-20261019-01-data/native-imports.csv).

These two source-load boots plus six workload boots account for all eight.
The two earlier archived-IR diagnostic compilations stop on the host and start
no guest. [Boot census](../../archive/experiments/rt-live/memory-source-20261019-01-data/boots.csv).

## Scope, identity and replay

The image is the previous FILE_LOCKING=y Linux 7.1.8#6/kernel 28f4a530b0,
SHA256 `3384ad26e22e7534c2a82ebe4d516aabd9c7bf94fc906fe6de7020d593aa9e40`.
The controller is the retained 54ee5b215 task-reason controller; the two source
versions are the prior correctly registered memory graphs, and the application
is the retained catalogue-complete client. Actual file hashes remain in
[the consumed inputs](../../archive/experiments/rt-live/memory-source-20261019-01-data/inputs.csv).
The compiler is LLVM 18.1.3; the inherited 2,048-subprogram limit
versus upstream 256 remains unchanged. No helper program reaches instruction
analysis in these source-load failures.

The source diagnostics rebuild two plugins from af1010181 and retain every other
borrowed compiler/runtime tool and the actual older WK recipe separately. The
shared Python control plane was dirty; its after-run copy is labeled as such,
not claimed as a frozen executed-source identity. Actual compiler commands,
input IR, outputs and tool binaries are retained. No isolated new compiler-rule
or control-plane-change gain is claimed.

Compatibility remains bounded to unchanged layout and the native mapping
backend's synchronization, ownership/lifetime, callbacks and destruction. The
workers select only at their idle boundary and wait for CLI descendants before
switching; the producer rolls back after complete descendant drain. Original and
eager policies perform different population work, but their mutable allocator
implementation is native. This is not two independent compiled mutable
algorithms, joint shared-write inversion, migration, arbitrary-stack quiescence,
zero-cost task routing or a per-function differential proof. The earlier
writable/inverse experiment 150431211 remains separate evidence. No new name is
added to the frozen af1010181 union of 3,686. [Headline](../../archive/experiments/rt-live/memory-source-20261019-01-data/headline.csv).

```sh
python3 tools/rt.py source --manifest MANIFEST --source-tree IMAGE_SOURCE [recorded options]
python3 tools/rt.py run --plan PLAN/plan.json --work FRESH_BUILD --out RUN --guest-jobs 1
python3 experiments/rt-live/memory-source/analyze.py \
  --raw results/rt-memory-source-20261019-01 \
  --out archive/experiments/rt-live/memory-source-20261019-01-data
```

The complete actual commands are retained as raw JSON. Native config preparation
only rebuilds generated build inputs; no new native image or whole-image eBPF batch
is built. For replay, restore the compact inputs with executable/symlink modes,
rebase the recorded paths and use fresh output/work directories. Output-only
extraction suffices for the report. Each extracted CSV is below 1 MB.

Landed evidence: `aa461de22`. After push, retired 13,488 own
completed regular files/29 symlinks, 354,897,804 logical
bytes. All 31 core CSVs reproduce byte-for-byte from CRC/member-SHA-checked
outputs.zip before and after deletion, with zero new compiler/KVM calls.
inputs.zip retains exact scoped code, image, programs, client, database, native
configuration, header variants, diagnostic tools, borrowed recipe/tools and plans.
Two RT roots remain, each below 3 GB. [Cleanup](../../archive/experiments/rt-live/memory-source-20261019-01-data/retirement.csv).

Largest older inactive RT outputs retired first: the pushed memory-helper
outputs.zip (55,608,678 bytes), after all 38 core CSVs reproduce exactly.
Its analysis and extract remain committed and its inputs.zip remains; the old
output archive is no longer available for a complete old report replay.
This run retains its own complete outputs archive.

On the subsequent controller-unlink step `526fc28b1`, retired this run's
pushed outputs.zip (2,928,918 bytes), the largest inactive
RT output archive, after31 core reader CSVs reproduced byte-for-byte. inputs.zip,
analysis and committed extracts remain;earlier full output-replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/memory-release-20261019-01-data/retirement.csv).
