# One changed definition, from edit to boot (2026-11-12)

**Status.** The table below is the earlier attempt, whose 208 s row is a
no-edit floor: its run's log begins `sed: can't read .../kernel/sched/core.c`,
so no definition had actually changed. A real edit now exists and is committed
— kernel `948ca580a7`, one statement moved inside `alloc_pid` — and the
measurement of it is job 598 (`TREE/raw/steps-edit-to-boot2`), recorded at the
end of this file. Read that section for the edit-to-boot figure; read the table
for what each stage costs.

Question (operator, 2026-11-07): after an edit to the kernel or the toolchain,
does a boot with the change appear within three minutes?

Setup. The persistent tree's own kernel copy is edited in place — one line,
`pr_info("EBPFOS edit-to-boot probe\n");` before `sched_init_smp()` in
`init/main.c` — and `experiments/edit-loop/edit_loop.sh` times the tree's
stages in order: `native`, `units`, `export`, `boot`, then the same four after
reverting the edit. Raw: `TREE/raw/edit-to-boot-20261112/times.txt`, one log
per stage.

| stage | with the edit | a second pass on a current tree | what the stage is |
|---|---:|---:|---|
| sync | — | 0 s | restore the checkout's file |
| native | **269 s** | **14 s** | Kbuild increment, then the Native link |
| units | **2,390 s** | **22 s** | `extract_units` and the per-unit lowering |
| export | **1,267 s** | **29 s** | one guest, every object loaded |
| boot | **252 s** | **143 s** | link the image and boot it against Native |
| **total** | **4,178 s = 69.6 min** | **208 s = 3.5 min** | |

**One changed definition costs 69.6 minutes; reverting the same definition
costs 3.5 minutes.** The revert is inside the three-minute target on the
build half (208 s) and the edit is 23 times outside it. That contrast is the
finding: the tree *can* reach a booted result quickly, and the cost is not the
work a single definition needs.

Where the edit's time goes:

- **units: 2,390 s (57% of the edit).** The stage was a `FORCE` target
  (`tools/aot/tree.mk`), so `units extract` rewrote the rule set for all
  31,517 units before any unit was considered, and every unit then re-lowered.
  `units.mk` was already per-unit incremental (`stages.mk` gives each unit one
  edge per stage, watching only its previous bitcode and its own plugin); the
  force made that unreachable. Fixed in `38d17dd0c3`: the linked IR the kernel
  edit changes is now the trigger. The revert's 22 s on the same stage is what
  the incremental path looks like when nothing has to be redone.
- **export: 1,267 s (30%).** Reverting costs 29 s, so this is the reload of
  every object whose verifier inputs changed, not the guest.
- **native: 269 s (6%)** against the revert's 14 s: Kbuild's dependency walk
  and the LTO relink of one changed object.
- **boot: 252 s** against 143 s: the image link plus the paired boots.

## After the units fix: the no-edit floor, not an edit

A second `edit_loop.sh` run on the fixed rules (`TREE/raw/edit-to-boot-after-
20261112/times.txt`, job 485) recorded:

| stage | with the edit (before) | this run (after the fix) |
|---|---:|---:|
| native | 269 s | 14 s |
| units | 2,390 s | 18 s |
| export | 1,267 s | 29 s |
| boot | 252 s | 147 s |
| **total** | **4,178 s = 69.6 min** | **208 s = 3.5 min** |

**That 208 s is a no-edit floor, not an edit**: the run's own log begins
`sed: can't read .../kernel/sched/core.c: No such file or directory`, because
the caller named the file without the kernel's `kernel/` prefix and the helper
ignored the failure. So the tree was unchanged when the four stages ran.

What the pair therefore establishes, and what it does not:

- **Establishes** the floor: with the `units` fix in place, taking an already
  current tree through native, units, export and boot costs 208 s, against
  4,178 s when the unit stage was a `FORCE` target. The stage-by-stage fall
  (2,390 → 18 s for units, 1,267 → 29 s for export) is the same tree and the
  same tool, so it is the fix's effect and not a machine difference.
- **Does not yet establish** the cost of one *changed definition* under the
  fixed rules: that number needs a run whose edit is really applied. VERIFIED
  has since made `edit_loop.sh` take only `TREE OUT` with `RUNG` and time an
  already committed change through `pipeline_run.sh`, so the next trial edits
  a committed input instead of a file named in an expression.

Corrected 2026-11-12 after VERIFIED's note that job 485's `sed` failed. The
earlier version of this section called 208 s the edit's cost; it is the floor.

## The real edit, committed and measured twice (CORE)

The 208 s figure was a no-edit floor. A real edit was made and committed:

- kernel `948ca580a7`: in `alloc_pid`, the `arg_set_tid_size` check moved
  above the two `MAX_PID_NS_LEVEL+1` stack arrays, so an invalid size costs a
  comparison instead of a 64-byte memset on a path that then fails. One
  statement moved, nothing else; parent `7845b7658d`.

Pipeline run 1 (`steps-edit-to-boot`, job 596):

```
Kernel: arch/x86/boot/bzImage is ready  (#1)
...
tools/aot/units.mk:71: *** missing separator.  Stop.
make: *** [tools/aot/tree.mk:63: tools] Error 2
boot rc=2 seconds=235
```

The build was a genuine incremental one: the log shows exactly one object
recompiled for the edit — `CC kernel/pid.o` — then `LD vmlinux.o`,
`.tmp_vmlinux1`, `.tmp_vmlinux2`, `arch/x86/boot/compressed/vmlinux`,
`setup.elf`, and `BUILD arch/x86/boot/bzImage`, i.e. **one definition's object
and the link chain, nothing else**.

So: **the kernel built with the edit** (61 references to `pid.c`, `bzImage`
ready), and the pipeline then failed in the `tools` target on a makefile
syntax error at `units.mk:71` — a file with uncommitted edits from another
lane (`git status` shows `tools/aot/units.mk` modified, adding a `touch $@` and
a dependency after `lower_unit`). The 235 s is a failure time, **not** an
edit-to-boot time.

What is established: a source edit to one definition reaches a built kernel in
under 235 s including whatever stages completed. What is not: the full
edit-to-boot figure, because the run stopped before `units` and `export`.

VERIFIED identified that failure as its own transient `units.mk` edit and
committed the fix at 21:03 (`f5bebe8565`); its job 597 then passed in 24 s, and
it confirmed kernel `948ca580a7` matches the current parent pin.

Pipeline run 2 (`steps-edit-to-boot2`, job 598) died because a second `make`
was run by hand on the same tree while the job owned it — the job's own process
was killed.

Pipeline run 3 (`steps-edit-to-boot3`, job 601) was killed at 414 s with
**exit 137** and no error: it was submitted with the `--kvm` group's 12 GiB
budget, and `extract_units` on a cold tree exceeds it (the earlier 4,178 s run
recorded ~5.7 GB for the units stage alone, and extraction precedes lowering).
The peak recorded in that job's own `memory.csv` was 30 MB, so the kill came
from the cgroup limit rather than from the tree's use.

Pipeline run 4 (`steps-edit-to-boot4`, job 602) reached **563 s** with 40 GiB
and then failed in the `prepared/preparation.csv` target on a **codegen
pipeline bug** at unit `0_10004`:

```
"returncode": -11        // bpf-codegen, unit 0_10004
```

Run by hand, the same command on the same unit returned **0**. The tree's
`bpf-codegen` is byte-identical to a fresh build (`4176d011...`), so the
segfault was transient, not a compiler defect. Runs 1–4 therefore give one
solid figure each: the kernel builds incrementally with a real edit
(`CC kernel/pid.o` alone) inside 235 s; the units stage runs ~24 parallel
`lower_unit` processes and the pipeline has not yet cleared it twice in a row
on this host.

Pipeline run 5 (`steps-edit-to-boot5`, job 605) failed in 107 s at the same
`units/0_10004` codegen bug.

Pipeline run 6 (`steps-edit-to-boot6`, job 607) ran the **fixed** compiler and
cleared units and preparation, then failed in the export stage at **2,317 s
(38.6 min)** with `export batches failed`. Its receipt records 1,989 failures,
of which 1,985 carry **no verifier verdict at all** — their batches' guests did
not finish (`RuntimeError: run guest incomplete`) — and only four carry a load
error (`-524` twice, `-62` a killed worker, `-12` once). Eight concurrent
guests inside one 40 GiB job is the likely cause, so the export width, not the
image, is what failed.

So the per-stage times from run 6 are: units and preparation cleared; export
started at roughly 8 minutes and ran about 30; the run ended at 2,317 s. A
per-stage total needs one more run with a narrower export.

### The unit that stopped runs 4 and 5: a compiler bug I had introduced

Runs 4 and 5 both failed at `units/0_10004` with `returncode: -11`. Reproduced
by hand with the pipeline's exact argv:

```
bpf-codegen -mtriple=bpf -mcpu=v4 -filetype=obj --source-invariants \
  --type-btf=native.vmlinux units/0_10004/type-names.bc -o o     -> rc=139
```

and **not** reproduced without `--type-btf`, which is why the first manual
check returned 0 and the failure looked transient.

The retained stack from job 604 identifies
`BTFDebug::visitSubroutineType` called by `processFuncPrototypes`. The old arity
lowering created a `DISubprogram` with a null subroutine type for an extern
without source debug information. Commit `32a48038f6` reuses the existing
physical ABI describer, constructs fixed-arity debug signatures, and prevents
the original variadic debug record from overwriting them. Job 606 passed real
object emission for four signatures with and without packaged debug metadata,
before `a11b7f97e2` shared a builder across the pass. LLVMContext owns metadata;
finalizing a temporary DIBuilder does not destroy those nodes. The earlier
builder-lifetime attribution was incorrect. The later successful replay uses
the combined changes and establishes no separate builder-lifetime cause.

Raw stack: `raw/verified-package-crash-20261112T215108Z/debugger.log`;
focused proof: `raw/steps-verified-arity-controls-20261112` in the isolation tree.

So runs 4 and 5 were not mechanical failures of the measurement: they were the
whole image exercising a compiler change of mine that the specialization arm
alone had not. Installing the fixed binary and re-running gives run 6.

## Run 7: the chain measured stage by stage, and two kernel oopses in the export

Run 7 (`steps-edit-to-boot7b`, job 613, heavy 40 GiB, `EXPORT_JOBS=4`, on
kernel `948ca580a7`) is the first run to walk the whole chain on a real edit:

| stage | what happened |
|---|---|
| native | kernel relink; `bzImage is ready` |
| units | ~35 min. Nothing was re-lowered: all 31,614 `units/*/result.json` predate the run, so it rebuilt the index and reused every unit |
| preparation | finished 00:51 (`inputs/prepared/preparation.csv`) |
| export | 15 of 16 batches wrote `objects/manifest.json`; **batch-007 never did** |

The export's remaining blocker is **two distinct kernel oopses**, both
deterministic, neither in the exporter:

1. `strlen+0x4` with `CR2 0`, called from `bpf_jit_aot+0x71f` ←
   `bpf_obj_get_info_by_fd` ← `__sys_bpf`, loading
   `btf_int_check_member` (batch-004, three retries). A NULL name reaches
   `strlen` on the JIT-metadata readback.
2. `module_section_image_free_work+0x70/0x120` with `RCX:
   dead000000000122` — **list poison, so a use-after-free** in the
   module-image teardown (batch-007, five retries).

Both are recorded for VERIFIED with the traces. The exporter itself was fixed
this run: a function the verifier refused no longer aborts the export
(`0f499cdac0`), which took the failure count from 1,989 (of which 1,985 were
starved guests at width 8) to 5 at width 4 — four verdicts and one killed
worker.

**So the edit-to-boot figure is still not one number**, and the reason is now
specific: the chain reaches export in about 40 minutes and export stops on a
kernel crash in the module image path. The kernel build itself with the real
edit took one object (`CC kernel/pid.o`) plus the link chain and completed
inside 235 s in run 1.

### Why run 7 does not finish: a retry loop over a deterministic crash

The export reached 15 of 16 batch manifests, then the miss count went **back to
14**: a batch's `objects/manifest.json` was removed and redone. batch-007 has
five `failed-load-*` directories and its serial shows the
`module_section_image_free_work` use-after-free each time. So the export's
retry path re-runs a batch whose guest dies deterministically, and the stage
never settles.

That is the shape to fix, on both sides: the kernel crash (VERIFIED's) and the
export's decision to retry a load that killed the guest instead of recording it
(an exporter matter, the same class as the verdict rule fixed in
`0f499cdac0`). Until then, run 7 is the stage profile and not a boot.

### Run 8: the same teardown crash on the newest kernel

Run 8 (`steps-edit-to-boot8`, job 618) built VERIFIED's newer kernel
`c7ed17bc56` and walked the chain to export again: preparation finished 01:44,
export started with width 4, and batch-007 died once more.

```
RIP: 0010:module_section_image_free+0xe/0xe0
BUG: kernel NULL pointer dereference, address: 0000000000000002
```

with a fresh crash directory created after the run's preparation
(`raw/verification-kvm/batch-007/failed-load-1794534653802365633`). So the
defect is not fixed by that commit, and the frame is now the first one in the
path: `module_section_image_free` itself, dereferencing `0x2`.

Across runs this single unit has produced three distinct oopses — this one at
`+0xe`, `module_section_image_free_work+0x70` with list poison
(`RCX dead000000000122`), and `bpf_jit_aot+0x71f` with `strlen(NULL)` on the
JIT-info readback. All deterministic, all in the load/teardown of batch-007's
objects. The job was killed rather than left thrashing the heavy slot.

**Edit-to-boot therefore has a stage profile and no boot figure yet**, and the
one thing in the way is a kernel teardown defect, not the measurement.

### The teardown crash traced to one store

Reporting the crash precisely, since it is what blocks the last measurement
(VERIFIED owns the file; nothing here is edited):

```
RIP: 0010:module_section_image_free+0xe/0xe0
BUG: kernel NULL pointer dereference, address: 0000000000000002
```

`kernel/module/main.c:3200`:

```c
void module_section_image_free(struct module_section_image *image, ...)
{
	image->mod.state = MODULE_STATE_GOING;   /* no NULL check */
```

so `+0xe` is that store into a bad pointer (`0x2`, a corrupt base rather than
a plain NULL). Its only caller on this path guards NULL
(`arch/x86/net/bpf_jit_native.h:93`):

```c
if (native->module) module_section_image_free(native->module, ...);
else native_image_release(native);
```

so `native->module` is **non-NULL but stale**: the image was already freed and
the free runs again, or `native->module` is not cleared when the image is
released. That also explains the second frame from the same unit —
`module_section_image_free_work+0x70` with list poison `dead000000000122`,
which is `list_del_rcu` on an already-removed entry. Two symptoms, one cause.

## The live transaction on 04-isolation: most pieces do not publish (2026-11-13)

Running the full live transaction once on the current configuration
(`live_transaction.py --split 2`, 16 batches → 32 pieces per arm):

| arm | pieces with a receipt | published (rc 0 with links) |
|---|---:|---:|
| runtime | 12 | **1** |
| aot | 2 | **0** (both `rc -524`) |

and the aot pieces fail with `EOPNOTSUPP` over ~925 functions each. So on this
configuration the live transaction's arms broadly **fail to publish**, and the
isolation then halves every failed piece — which is the shape that cost seven
hours, not a slow guest.

Three separate causes were found and fixed on the way to knowing this:

1. **Serial isolation** (operator, 2026-11-13): `run()` recursed into one half
   at a time. A failing batch's halves now go into one `pending` set that a
   single pool drains a level at a time (`isolate_levels`), bounded by memory
   (width 3 here). Proved with a stubbed guest: 12 pieces over two levels in
   1.50 s where the serial path is 3.6 s, ten concurrent starts.
2. **Empty batch** → `range() arg 3 must not be zero`: a batch whose entries
   are all excluded leaves no lines. Guarded.
3. **A busy guest was unbounded**: `timeout_seconds` reaches `GuestProcess` as
   `--idle-timeout`, so a guest whose workload keeps the console talking never
   trips it — measured thirty minutes with zero receipts and every guest at
   100 % CPU. Each guest now runs in a thread and the piece waits its bound
   plus a minute of export; a piece still running has no receipt and is halved.

What remains is the publish failure itself, and its cause is now exact.
Recounted after the run settled: **runtime 1 published of 32, aot 0 of 37** —
68 pieces attempted, one published. One runtime piece's own logs show why:

```
loading  object-0_5125.o
functions  verified 0  trusted 0  native 0  pipeline_bugs 946
libbpf: prog 'pidfs_fh_to_dentry': BPF program load failed: -EINVAL
verified rejection  pidfs_fh_to_dentry  -22
```

**One object fails to load and the batch's atomic publication takes all 946
functions down with it.** That is the shape the isolation exists to localise —
but a 946-function batch needs ten halvings to reach one function, which is why
the transaction looked like hours of halving rather than a slow guest.

Confirmed on a second, isolated run of that batch's two pieces: they fail on
**different** objects with **different** errors, and each reports the same
`pipeline_bugs 946`:

| piece | object | function | error |
|---|---|---|---|
| batch-002-c00 | `object-0_5125.o` | `pidfs_fh_to_dentry` | -22 (`EINVAL`) |
| batch-002-c01 | `object-0_6143.o` | `acpi_pci_root_get_mcfg_addr` | -2 (`ENOENT`) |

So it is a **class**, not one function: one object that fails to load takes an
atomic 946-function publication down with it, and a 946-function batch needs
about ten halvings to reach the culprit.

A finer split shows what the pieces are made of, and it does **not** fix the
publish. Cutting the same batch 16 ways (about 59 functions each) gives pieces
whose own loader reports:

```
loading  object-0_4213.o
functions  verified 7  trusted 9  native 0  pipeline_bugs 103
verified rejection  __traceiter_iomap_iter_dstmap  -28
verified rejection  trace_event_raw_event_iomap_range_class  -22
verified rejection  pidfs_remove_pid  -22
```

and its controller stderr names a single cause for all of them:

```
pipeline bug: load object-0_4213.o: Unknown error 524 (-524)
```

So `pipeline_bugs 103` is **one object's `-524` applied to every function the
batch holds**, not 103 independent failures — the count is the batch size. The
same shape appeared in the 946-function piece (`object-0_5125.o`, -22 for
`pidfs_fh_to_dentry`) and in the other half (`object-0_6143.o`, -2 for
`acpi_pci_root_get_mcfg_addr`).

The live-transaction figure therefore waits on **one object per batch failing
to load**, whatever its error, because the publication is atomic. Isolation
does find it, at a cost of log2(batch) rounds per batch; the fix is for that
object to load, which is the loader path VERIFIED owns. The live-transaction figure on this
configuration waits on that class, which lives in the loader/verifier path
VERIFIED now owns — and it is also why "isolate in parallel" has to be paired
with a small piece size, since the cost is the number of halvings, not the
guests.

### The loader was rebuilt; the failures are the same

The tree's `image-link` was from Nov 10 19:21, before several loader
commits, so it was rebuilt from the current source (`tools.toolchain
image-link`, 04:07) on the theory that a stale loader explained the
failures. Rerunning the same batch's two pieces against it:

```
batch-002-c00   loading object-0_5125.o   verified 0 trusted 0 native 0 pipeline_bugs 946   rc -524
batch-002-c01                                                                              rc -2
```

Byte for byte the same outcome. So the failures are the object loads
themselves, not the loader's age, and the earlier conclusion is unchanged:
one object per batch fails to load and the atomic publication carries all of
its functions down with it.

Two operational notes from this: `inputs/prepared/entries.json` had
disappeared (the export runs that were killed had set the joined result
aside), and it is back with all **29,422** entries; and the tree's loader is
now current with the checkout's source.

### 664: units refreshed, export killed before its first batch reported

Run 664 was `make units export` on the rebuilt Native. `units` finished with
`rc=0` in **3,029 s** and wrote `compilation.json` at 07:05, so the units were
extracted and re-lowered against the 06:19 Native rather than reused. The
export then re-ran its own prerequisites (sync, pahole, preparation,
`prepare_image_inputs`, `census_export`) and reached `export batch workers: 4`
— and no batch reported from then until the job was killed at 07:35, twenty
minutes later.

What the state actually is, checked rather than assumed:

- **15 of 16 batch manifests are on disk**, all written at 07:30 on 11-12,
  i.e. by an earlier run. They are not 664's output.
- batch-007 has six `failed-load-*` directories, dated **11-08 08:38, 08:52,
  09:09, 09:34 and 11-13 01:07, 01:50** — every one of them before 664 began
  at 06:15. So they are evidence of the earlier attempts, not of this one.
- each of them ends in the recorded teardown oops (`module_section_image_free
  +0xe`, address `0x2`, from `bpf_jit_free` under `bpf_prog_free_deferred`),
  so none reaches `RT_COMPONENT_COMPLETE` and the host's `guest incomplete`
  is the correct reading of those attempts.
- batch-007's newest object is from 00:01, and its `functions.csv` (17,797
  objects, rows `verified` with `export_errno 0`) sits beside
  `manifest.json.previous` — the pre-crash attempt, not a current success.

**So this run adds no new evidence about batch-007 either way**: the units are
fresh and the export's batches had produced nothing in twenty minutes when it
was killed. What the six directories still show is the shape worth fixing —
the exporter re-runs a batch whose guest died in a crash it can already see in
the serial, instead of recording the crash as that batch's verdict.
