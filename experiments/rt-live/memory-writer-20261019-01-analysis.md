# Rebase restored source headers before compiling the memory writer

The shared configured-source intake now locates the saved source root from
Kbuild's absolute C input and relative object path. A missing or stale
`build/source` symlink no longer leaves old source includes, forced headers or
prefix maps behind when `--source-tree` selects another tree. Generated includes
stay relative to the configured build. Non-Kbuild recipes can still use their
existing source anchor;an unlocatable root refuses instead of silently compiling
mixed headers. Default intake without a source-tree refresh stays unchanged.
There is no function-specific case or C-source rewrite.

In the five-original memory cut, **compilation rises4→5;complete admissions
stay4→4;runtime exports stay2;new whole-image linked names0**. The newly compiled
`__vm_munmap` now reaches its real next contract failure: `current->mm` is
untrusted at native `__mmap_lock_do_trace_start_locking`. It is never linked or
executed. The full allocator path and PoCs5/6 remain unaccepted.
[All source outcomes](../../archive/experiments/rt-live/memory-writer-20261019-01-data/sources.csv),
[summary](../../archive/experiments/rt-live/memory-writer-20261019-01-data/summary.csv).

## Matched source repair and honest load failures

The exact before/after cut selects `__vm_munmap`, `vm_munmap`,
`__x64_sys_munmap`, `__x64_sys_mmap` and `ksys_mmap_pgoff` through
`tools/rt.py source`, using original configured C, direct closure and the existing
checked source-provider joins. All compiler/front-end binaries, image, generated
configuration and selected source files stay fixed. Only the Python source-root
rebase changes between the two framework snapshots.

The saved header's `task_struct` has176 members versus178 in image BTF,although
both records occupy2368 bytes. The two existing task-view fields occupy former
tail padding. The old intake uses that stale header despite receiving the correct
selected C file and `--source-tree`;the restored native build has no source link.
The fix produces a178/178 complete source/image match. The existing typed
current-task read producer then binds,while its source initializer still fails
the stronger writable-storage obligation. Both storage metadata fields remain
absent. No prefix-layout exemption, pointer-trust annotation, initializer waiver,
new KOperation or verifier change is introduced.
[Layout controls](../../archive/experiments/rt-live/memory-writer-20261019-01-data/source-layout.csv).

All three original C units (`mm/vma.c`, `mm/mmap.c`,
`arch/x86/kernel/sys_x86_64.c`) have equal hashes in the saved/selected trees;
the scheduler header differs. Host controls compile actual frontend inputs and
check refreshed ordinary/forced headers, retained generated config, untouched
sibling roots, a missing source link, a misleading source link and refusal when
neither the saved Kbuild pair nor an existing anchor identifies the old root.
The old implementation reproduces two failed test cases;all57 final shared
source tests pass. These host tests include orchestration diagnostics,not host
BPF execution. [Source hashes](../../archive/experiments/rt-live/memory-writer-20261019-01-data/source-comparison.csv).

The first setup accidentally selected `__vm_munmap` from mmap.c rather than its
actual vma.c, and borrowed the earlier3384ad26e image. That root stops at source
intake;other roots retain their real load failures. Corrected before/after
compilation uses the matching353d4ca3c image. Their initial load attempts then
all stop before instruction analysis:the manually rebuilt loader linked the
older canonical libbpf,whose load-options object lacks the required authority
fields. The existing field-authority callback correctly returns EOPNOTSUPP.
The loader is rebuilt with the matching82ce3bf1 library;each initial compiled
JSON/object set is consumed unchanged by `--from-phase verify` in fresh work/output
directories. These recoveries are loader packaging,not a compiler/verifier gain.
Both loaders,library hashes and all initial attempts remain.
[Identities](../../archive/experiments/rt-live/memory-writer-20261019-01-data/identities.csv),
[boot census](../../archive/experiments/rt-live/memory-writer-20261019-01-data/boots.csv).

There are **12 real KVM boots**:two initial input/image diagnostics,four short
load-options diagnostics,four proper source-admission boots and the final
separate-native/compiled application pair. The short-options attempts receive
no instruction-analysis or admission credit. An initial runtime-input restoration
also omitted six catalogue-referenced object/field files;its host stat failure
starts no guest. Restoring those retained files repairs packaging.

## Ownership is the next actual writer barrier

With matching headers and loader,all four earlier complete admissions remain.
`__vm_munmap` compiles and enters the actual L1 verifier. Its log carries
`untrusted_ptr_mm_struct` through the pointer load and reaches instruction45:

```text
43: r1 = r6                    ; R1=untrusted_ptr_mm_struct()
44: w2 = 1
45: call __mmap_lock_do_trace_start_locking#26290
R1 must be referenced or trusted
```

The verifier checks the trace-enabled branch regardless of its observed runtime
flag. A trusted current-task result does not prove that its loaded `mm` owns a
reference or has a trusted lifetime. Neither tracing nor the rejection is erased.
The original source locking, native calls and budgets remain intact. This step
makes no prediction of admission after clearing that first ownership boundary.

Entry preparation still emits the two syscall exports and `vm_munmap`.
Standalone `ksys_mmap_pgoff` retains `emit: native_register_limit`;its admitted
original body is composed within the mmap graph through the existing checked
provider path. `vm_munmap` has native BTF/ELF but no supported per-task syscall
entry. These are separate preparation/routing failures,not missing native bodies
or extra covered-through-linked-caller names.
[Every preparation outcome](../../archive/experiments/rt-live/memory-writer-20261019-01-data/preparation.csv).

## Shared named runtime and two real application groups

The same `tools/rt.py run` interface first links original/eager mmap+munmap views.
A require_all request for all five originals returns ECANCELED. It preserves the
previous active bindings,candidate/version identities,history depth2,known
selection and clear recovery state. The otherwise-valid refreshed syscall
members remain unapplied. No incomplete writer graph is published.
[Per-member refusal](../../archive/experiments/rt-live/memory-writer-20261019-01-data/upgrade-refusals.csv),
[complete journal](../../archive/experiments/rt-live/memory-writer-20261019-01-data/live/named-commands.csv).

The pipeline then links fresh whole two-export views,offers them after launch,
and delegates them to both persistent SQLite process groups. It unlinks,commits
and retires all producer candidates before releasing CLI batches. The receiver
root closes its own owner too. Existing callers execute both versions without
per-function setup or any new component-call operation. The worker selectors
remain cooperative cold boundaries;this is not remote arbitrary-stack switching.

Both guests pass **20 CLI batches/1,080 query results,64 compatibility checks,
36 VMA/unmap checks,64 failed-open/retry checks,eight worker trial/alias records
and four exact stdout/hash comparisons**. All ten paired application windows
have positive overlap. Both groups retain the same67,268,608-byte read-only inode.
The observed compiled guest records **1,208 workload entries**,including1,136
ordinary CLI/loader calls through actual original/eager versions4/5,both exports
and both groups. The two version3 candidates prepared during the refused upgrade
receive no application execution credit. Final join drains the owned tree,
all ten candidate roots retire,and every final program-ID lookup returns ENOENT.
This observes reference release,not physical JIT-page reclamation.
[Checks](../../archive/experiments/rt-live/memory-writer-20261019-01-data/checks.csv),
[actual entry attribution](../../archive/experiments/rt-live/memory-writer-20261019-01-data/entry-attribution.csv),
[lifetimes](../../archive/experiments/rt-live/memory-writer-20261019-01-data/lifetimes.csv).

Representation is unchanged and checked against the actual image. Native lower
VM code still supplies mutable-state synchronization,lock order,ownership,
callbacks and final-reference handling. Retained aliases,concurrent queries,
trial rollback and final drain are bounded compatibility observations. Migration,
queued compiled callbacks,joint shared-write inversion and two independent
compiled mutable algorithms remain unaccepted. No new price or per-call timing
is measured;the earlier [4.88%/5.37% bounded application benefit](live-delegation-20261019-01-analysis.md)
remains a separate cohort.

Raw: `results/rt-memory-writer-20261019-01/`. The accepted image is353d4ca3c
(SHA256 `353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`),
Linux7.1.8/kernel28f4a530b0,FILE_LOCKING=y,CONFIG_NET=n. The image keeps the
inherited2,048-subprogram ceiling versus upstream256. Compiler code is the frozen
9155326fe framework plus this source-intake fix,Clang/LLVM18.1.3;actual consumed
compiler SDK headers are from kernel3280041e0,recorded separately from the image.
Entry tools and eager graph are retained matching-image inputs. No kernel/gitlink,
native registration,verifier,JIT,budget or KOperation change occurs.

```sh
python3 experiments/rt-live/memory-writer/analyze.py \
  --raw results/rt-memory-writer-20261019-01 --out /tmp/rt-memory-writer-readback
```

Input/output bundles retain exact code,tools,headers,config,images,binaries,
failures and successful outputs. Output-only replay needs no guest or compiler;
member SHA256/CRC and exact extracted CSVs are checked before scratch retirement.
Each CSV is below1MB. The next substantive task is the real `mm` ownership
contract,not more wrapper controls or a claim that this PoC moved the headline.

Landed runtime/evidence: `1f111e42f`. After push, retired 19,912
own regular files/52 symlinks (524,077,802 logical bytes).
All 24 core CSVs reproduce exactly from SHA/CRC-checked outputs.zip before and
after deletion with zero new compiler/KVM calls. Input/output bundles remain;
two RT roots remain, each below 3GB. The largest inactive RT output archive,
prior memory-generation outputs.zip (2,929,649 bytes), was
also retired after 41 exact core CSV readbacks. Its inputs.zip,analysis and
extract remain; complete prior raw-output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/memory-writer-20261019-01-data/retirement.csv).

On subsequent name-only discovery repair `2bbadc11c`, this run's pushed
outputs.zip (5,812,965 bytes), the largest inactive RT
output archive, was retired after 24 core CSVs reproduced byte-for-byte. The
analysis,extract and inputs.zip remain; earlier full-output replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/named-source-20261019-01-data/retirement.csv).
