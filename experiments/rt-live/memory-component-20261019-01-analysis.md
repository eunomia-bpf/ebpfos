# Catalogue-complete per-process mmap and munmap component

Raw: `results/rt-memory-component-20261019-01/`. Each resident version now
contains **two checked syscall exports**,__x64_sys_mmap and__x64_sys_munmap.
Two co-running SQLite process groups select different versions of that whole
component through the existing named interface. Both real call paths execute:
**746 compiled mmap calls and458 compiled munmap calls**,1,204 total,including
1,136 in unchanged packaged CLI descendants. This grows this demonstration's
per-process export set **1→2**,with four resident program graphs. **New
whole-image linked names0**;both names already belong to the frozen3,681-name
union. No per-call median/tail is measured.
[Every function](../../archive/experiments/rt-live/memory-component-20261019-01-data/live/functions.csv),
[component/headline](../../archive/experiments/rt-live/memory-component-20261019-01-data/headline.csv).

The shared `runtime.link.catalogs.component_names` helper derives the complete
function list from the offered catalogues,including refused rows. Versions
must have the same nonempty,unambiguous member set. SQLite's read-only and
writable workload planners use this helper rather than separate name readers.
The former read-only plan silently selected only mmap even when munmap was in
the catalogue. The actual old planner reproduces that omission on these two
export catalogues;the new planner includes both in each require_all request,
and assigns distinct observer slots. The live loader remains the admission
and context authority. No per-function loader branch or new component-call
operation is introduced.
[Before/after selections](../../archive/experiments/rt-live/memory-component-20261019-01-data/selection-completeness.csv).

All image construction,source compilation,verification,preparation and workload
execution use `tools/rt.py image/source/run`. The plan generators supply command
data;the report reuses the shared task/SQLite readers. There is no second guest
runner,interpreter,JIT or verifier. Native Linux is a separate boot of the same
L1-enabled image without target replacement,not a new upstream-stock build.

The original unmap cut selects __x64_sys_munmap,vm_munmap and__vm_munmap from
unmodified configured C. Two compile but libbpf stops before verification:
their __vm_munmap extern has no kernel-symbol section. The original native body
and BTF function already exist in that image;this message is **not** proof of
missing kernel BTF. The native callable declaration and compiled extern
classification are missing. The helper's own compiled body separately refuses
current_task storage binding and remains unaccepted.
[All stages](../../archive/experiments/rt-live/memory-component-20261019-01-data/source-outcomes.csv).

The existing native-interface builder registers the original __vm_munmap with
its exact three-argument C prototype and sleepable/destructive flags. It retains
the original body;no replacement implementation or KOperation is created.
The [declaration input](../../archive/experiments/rt-live/memory-component/native-abi.def) also retains the
previous ksys_mmap_pgoff scalar-tail boundary. Re-verifying the old unclassified
BPF objects still fails. Fresh original-source compilation against the checked
boundary then admits/prepares both unmap wrappers:11/14 driver instructions.
The helper's own current_task refusal remains. Its source wrapper vm_munmap is
also prepared;this per-process component exports the two syscall entry points,
not a third independent helper entry. vm_munmap's wrapper logic is folded into
the compiled syscall path;__vm_munmap's state-changing VMA implementation stays
in the declared native set. No missing-entry or extra own-entry credit follows.

The first whole-component workload trial correctly rejects both require_all
links. Its reused mmap objects have an old-image BTF call ID;the new image
reports `kernel btf_id 33744 is not a function`. The newly checked munmap
candidate reports component_incomplete and never publishes. Both active sets
and histories remain empty;exec refuses EINVAL and rollback retains ENOENT.
The common pipeline rejects the trial. That failed compiled guest earns no
workload or execution credit. Both failed-trial boots and full diagnostics
remain. Fresh original/eager mmap source builds on the new image admit and
prepare independently (25/30 driver instructions);the final trial uses all
four newly checked graphs. No stale object is relabeled current or repaired
by weakening a loader check.
[Failed trial](../../archive/experiments/rt-live/memory-component-20261019-01-data/stale-image-refusal.csv).

The final native/compiled pair passes **20 CLI batches,1,080 SQL queries,64
mapping/error/retained-connection checks,36 unmap state checks and4 exact
stdout/database-hash comparisons**. Both groups share one actual immutable
SQLite database inode;all five batch windows overlap. Each selected view
contains both exports. Both versions execute in CLI descendants of each group.
After children drain,the two producer rollbacks finish native/history0.
[Attribution](../../archive/experiments/rt-live/memory-component-20261019-01-data/entry-attribution.csv),
[shared receipts](../../archive/experiments/rt-live/memory-component-20261019-01-data/live/named-commands.csv).

The unmap controls use ordinary syscalls,not a test entry. Zero length and
unaligned requests return EINVAL without destroying the existing alias.
Removing a middle page leaves a real VMA hole (mincore returns ENOMEM),while
both neighboring file-backed pages retain the expected bytes. Final unmap
cleans up the surviving islands. These three cases run under native,original
and eager selections in both groups and match the separate native boot.
[Actual state checks](../../archive/experiments/rt-live/memory-component-20261019-01-data/unmap-state.csv).

Compatibility remains bounded:layouts and field representation are unchanged;
Linux's original mapping/unmapping helpers retain locking,ownership and VMA
lifetimes. Completed aliases/connections survive code selection changes;
synchronous CLI children drain before their owner switches,and peer selection
is independent. Rollback restores future code selection and preserves completed
effects;it does not undo arbitrary shared writes or migrate layouts. The mmap
variants still differ by the existing eager-population policy,and the unmap
body is the same source in both resident versions. These are **not two
independent compiled mutable allocation algorithms**. Full PoCs5/6 and complete
memory replacement remain unaccepted. The credential writer's loaded-pointer
ownership/lifetime refusal also remains.

There are **nine KVM boots**:five scoped source-admission boots,two failed-trial
boots,and the final successful native/compiled pair. Compilation of the whole
image to eBPF is never run. The new image uses committed kernel28f4a530b0,
Clang/LLVM18.1.3 and the existing encoder/native-interface pipeline;its bzImage
SHA256 is `512afa4a3379da2035b6012aaa76c3a1e0b6529b956d6a96bfa6a8e7e6eacf96`.
The inherited2,048-subprogram cap versus upstream256 remains unchanged.
No kernel gitlink,verifier semantics,budget or kernel source changes occur.
This is a fresh declared-boundary/image application,not an isolated compiler
rule comparison. All raw native build commands and actual source receipts are
retained. Twelve catalogue/complete-selection host controls pass;the preceding
single-export owner-open run still reproduces all21 core CSVs exactly offline.
[All boots](../../archive/experiments/rt-live/memory-component-20261019-01-data/boots.csv).

This observed run supplies **no new price credit**. Its captured application
intervals are functional diagnostics;`measured_CLI_batches` in the common reader
counts checked batches here,not probe-free prices. The earlier one-export
7.05%/7.35% SQLite benefit and losing tails remain separate and do not price
this larger component. No new timing study or zero-overhead claim is made.

Generate a plan from matching whole-version catalogues with the existing
SQLite plan helper;it derives the names automatically. Execute with
`python3 tools/rt.py run --plan PLAN --work FRESH_BUILD --out RUN --guest-jobs 2`.
Extract the final workload,all source stages and retained failures with:

```sh
python3 experiments/rt-live/memory-component/analyze.py \
  --raw results/rt-memory-component-20261019-01 \
  --out archive/experiments/rt-live/memory-component-20261019-01-data
```

Landed component/planner/native-boundary evidence: `6b322a923`. After that
commit reached origin/main,retired14,014 own regular files and47 symlinks,
900,610,738 logical bytes from this completed step's nested build and expanded
raw outputs. Both remaining RT roots are below3GB;canonical/native base and
borrowed compiler inputs are untouched. [Step retirement](../../archive/experiments/rt-live/memory-component-20261019-01-data/retirement.csv).

Largest inactive older outputs retire separately after their analyses/extracts
are confirmed pushed:the original SQLite-named and mutable-CLI outputs.zip
files,total155,962,913 bytes. Their committed analyses,CSVs and input archives
remain;their complete historical output replay is retired. Current component
receipts and the preceding single-export control's active readback remain.
[Older outputs](../../archive/experiments/rt-live/memory-component-20261019-01-data/older-output-retirement.csv).
Combined removal is14,016 regular files/47 symlinks and1,056,573,651 logical
bytes,not a claim of net physical disk space freed.

This step's `inputs.zip` retains the exact images,candidate graphs,managers,
client,database,plans,scoped build/source material and symlink records;
`outputs.zip` retains all nine actual boot receipts and source/failure outputs.
All CRCs and manifest member SHA256s pass. All26 core CSVs reproduce byte for
byte from extracted outputs,before and after expanded-original retirement,
with zero compiler/KVM invocations. The earlier single-export21 core CSVs also
reproduce exactly with the new reader. Separate retirement CSVs describe cleanup
and are outside the26 core count. Manifests/counts remain in `archives.json.gz`
and `retirement.json.gz`. Extract outputs into a temporary repository-shaped
root and point the report command at its raw directory for offline readback.
For fresh KVM replay,restore input paths with Unix executable modes and actual
symlinks from the ZIP attributes;the retained canonical native base and compiler
SDK remain required for source/image rebuilding.

After the later writable component evidence150431211 was pushed and this
run's26 core CSVs reproduced exactly with the current reader,the inactive
outputs.zip archive was retired. inputs.zip,committed analyses/extracts and
archive/retirement manifests remain;full historical output replay is retired.
[Retirement record](../../archive/experiments/rt-live/memory-helper-20261019-01-data/older-output-retirement.csv).
