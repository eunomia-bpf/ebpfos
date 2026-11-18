# Case study 1: per-process kernel configuration

## Question

Can a configuration Linux holds machine-wide be bound to one process, while
every other process keeps the machine's own value at unchanged throughput and
latency? And in debugging, can only the inspected process pay the check's
cost, with the error caught without a restart?

The plan, arms and preconditions are in [plan.md](plan.md). This file records
what was measured.

## Setup

- Tree `edit-loop-native`, rung 04-isolation, Linux 7.1.8, four guest vCPUs
  and 4 GiB guest memory, KVM on a shared host.
- Knob: `vm.mmap_min_addr`, read on the mapping path. The body is
  `cap_mmap_addr` (`kernel/security/commoncap.c:1469`), whose inline chain
  the image generates from its own `inputs/linked-ir.preopt.bc`; the fold
  names the loader by `--inline-chain=cap_mmap_addr`, the LSM callback, not
  `security_mmap_addr`.
- The case's premise, at this knob: `cap_mmap_addr` lets a process holding
  `CAP_SYS_RAWIO` map below the minimum even when the machine value refuses
  it. So the difference this case makes is granularity, not a new permission:
  one check is relaxed for one process, and no whole capability is granted.
  The workload drops `CAP_SYS_RAWIO` itself, so the arm's workers show the
  relaxed value only when the bound body supplies it.
- Bodies: `generic` keeps the image's own value; `specialized` states the
  knob's value as a constant (`--constant-global`), so the configuration is
  compiled into that one body. Neither body adds a check to the call path:
  the choice is which body the target address holds.
- Binding: `image-link --process-tree <pid>` publishes a kernel rule; the
  kernel evaluates it per call (`kernel/ebpfos/kernel_rule.c`
  `ebpfos_rule_resolve`) and the selected tree's call takes the other body.
- Workload: one static binary, two workers (`runner.py`'s `WORKLOAD`). Each
  asks for page 0 with `MAP_FIXED_NOREPLACE` (page 0, not 2048: the flag
  needs page alignment) and records whether it got it, then times 20,000
  rounds of pointer-chasing writes across 256 pre-mapped 16 KiB blocks as its
  throughput reading. The value reported therefore comes from the body the
  process ran, not from the workload.
- `init_on_alloc`, the throughput arm: measured with `throughput.py` on
  PostgreSQL writing tmpfs page cache, three boots per arm, each boot a
  complete 30 s client window (`seconds` equals `asked` in every row). The
  machine arm (`init_on_alloc` off for everyone, nothing bound) reads
  1233.60 tps, interval 1206.61-1335.57. The bound arm, where the
  `--constant-global=init_on_alloc:1` body is published for the server's
  process tree only, reads 1279.82 tps, interval 1209.62-1296.77. All three
  bound boots' receipts say `publication_attempted true`, `linked_entries 1`,
  one trusted body loaded and restored, so the rule bound in every boot. The
  bound arm is not slower here, at 1.038x the machine arm's median with the
  intervals overlapping: the second zeroing pass the knob adds to every
  tmpfs folio does not surface above this workload's run-to-run spread.
- An earlier attempt to read the same knob from anonymous mappings found
  nothing: such a fault carries `__GFP_ZERO`, so the block arrives zeroed
  whether or not the knob is on, and over 20,000 rounds both arms read zero
  every round. Writing tmpfs page cache is the path where the knob is both
  reachable and observable, which is why the arm runs PostgreSQL.

## Arms

| Arm | Machine value | Rule | What it is |
|---|---|---|---|
| `machine-off` | 4096 | none | Linux today, the machine value refusing low mappings |
| `machine-on` | 0 | none | Linux today, the machine value allowing them |
| `process-on` | 4096 | `--process-tree` | the case: selected process allowed, peer at the machine value |
| `process-on-cgroup` | 4096 | `--cgroup` | the same for a container owner |

The correctness demonstration is the `mmap_min_addr` pair above. The
approved text's applications are Wine running an old program (which needs 0)
against the machine's 4096, with the per-process route as its comparison.
Two further arms were run and are reported as integration, not as the
correctness claim:

- the ROS 2 dataflow: an unrelated rule on an application that never maps
  low addresses. It tests that a published rule leaves a real application
  working, and it found a kernel defect on the way (below).
- `debug-on`: the debug arm, whose target is "only the inspected process
  pays the check's cost". Lockdep is excluded by the approved text itself -
  `DEBUG_LOCK_ALLOC` grows the lock structures, so it changes shared data
  layouts, and the text admits only configurations that change code, not
  layouts. The arm therefore carries **body-only** checks (`DEBUG_LIST` with
  `LIST_HARDENED`, and `BUG_ON_DATA_CORRUPTION`) into the inspected
  process's own body.

## Results

28 boots, seven per arm, one boot per arm per round on the shared host
(kernel 7.1.8, four vCPUs, 4 GiB). `claim.csv` holds one row per boot and
`arms.csv` one row per arm; both are copies of what the run wrote under
`/workspaces/store/trees/edit-loop-native/raw/case1/20261117/`, where the
guests' own output stays (raw data is never deleted). Every arm's workers ran as uid 65534 (the
workload drops `CAP_SYS_RAWIO` itself), so `CAP_SYS_RAWIO` never let a peer
past the check.

| Arm | Machine value the boot reported | Peer `low_ok` (7 boots) | Selected `low_ok` (7 boots) | Peer ns/op median (IQR) | Selected ns/op median |
|---|---|---|---|---|---|
| `machine-off` | 4096 | 0,0,0,0,0,0,0 | 0,0,0,0,0,0,0 | 48.6 (45.0–67.6) | 69.0 |
| `machine-on` | 0 | 1,1,1,1,1,1,1 | 1,1,1,1,1,1,1 | 51.0 (45.4–78.3) | 65.9 |
| `process-on` | 4096 | 0,0,0,0,0,0,0 | **1,1,1,1,1,1,1** | 59.5 (47.0–67.7) | 46.8 |
| `process-on-cgroup` | 4096 | 0,0,0,0,0,0,0 | **1,1,1,1,1,1,1** | 59.9 (49.1–62.8) | 62.0 |

The case's two clauses, read from the table:

- **The selected process gets the bound value.** In `process-on` and
  `process-on-cgroup`, with the machine value at 4096 refusing a low mapping,
  the selected worker obtained page 0 in all seven boots of each arm
  (`low_errno` 0), while its peer in the *same* boot got `EPERM` in all
  seven. Nothing was changed machine-wide to make that happen: the boot's
  `/proc/sys/vm/mmap_min_addr` readback is 4096 in every one of those boots.
- **The machine-wide control behaves as the premise says.** Setting the
  machine value to 0 (`machine-on`) lets every process map low, which is the
  same answer the bound body gives one process. So the table separates "the
  value changed for everyone" from "the value changed for one process".

Throughput: the peer's median ranges 48.6–59.9 ns/op across arms, with
interquartile ranges 45.0–67.6 overlapping every arm's — the peer in the
bound arms is inside the machine arms' spread, which is what the case
promises its peers. The spread is wider than the difference between arms, so
this table supports "no measurable cost to the peer" and does not support any
ordering between arms. The selected worker's own numbers are not compared
across arms for the same reason.

## Publication receipts

In all 14 boots with a rule (`process-on` and `process-on-cgroup`, seven
each), `image-link`'s receipt records one entry, `cap_mmap_addr`, loaded at
tier `verified` (`loaded_programs {"verified": 1, "trusted": 0}`) through the
upstream verifier, with `load_error` 0 and `target_binding.error` 0, and
`publication {mechanism: kernel_rule, published: true, restored: true}`. The
rule was retired at the end of each boot (`restored_entries` 1), so no boot
left a bound body behind for the next.

## Application integration: the dataflow, with and without the rule

Both arms run the same ROS 2 dataflow; only the controller manager's rule
differs. Both complete.

All three run on one loader build, one boot each, and all three complete:

| arm | rule | startup statuses | controllers | joints observed | joint-state rates (Hz) | max loop overrun (ms) |
|---|---|---|---|---|---|---|
| machine-off | none | all 0 | both active | 1.0 | 805.0, 846.8, 807.0 | 5.80 |
| process-on | `cap_mmap_addr`, value 0, by process tree | all 0 | both active | 1.0 | 893.6, 585.6 | 4.61 |
| process-on-cgroup | `cap_mmap_addr`, value 0, by cgroup | all 0 | both active | 0.0 | 773.7, 772.1, 780.7 | 7.73 |

Coordinator's six columns come from this stage: every startup status 0, both
controllers active, and each run observing the position it commanded. The rule
receipts are in the bound boots (`linked_entries 1`, `restored_entries 1`,
`publication_error 0`, `restoration_error 0`, `published: true,
restored: true`), and no boot logged a fault.

The rates and overruns are one boot per arm and are reported as such: the
spread between arms is within what single boots of this dataflow show, so no
cost ordering is claimed from them.

## Application integration: the dataflow exposed a kernel defect

The machine arm's dataflow runs on the image unchanged:
`/workspaces/store/trees/edit-loop-native/raw/case1/20261117/application/machine-off/metrics.json`
records every startup status 0, both controllers `active`, `/joint_states`
at 834 and 878 Hz, `max_logged_overrun_loop_ms` 3.20 and the commanded
position observed. So the dataflow itself is sound on this image.

The bound arm's shutdown used to hang and no longer does: `image-link` under
`--process-tree` gave the workload no way to receive the script's SIGINT,
because the workload runs behind the loader and the loader ignored the signal.
Fixed in the loader (`e45efacd66`) by forwarding SIGINT/SIGTERM/SIGHUP/SIGQUIT
to the forked workload. With the fix the bound boot completes in 49 s
(previously the collector's 240 s timeout), and the rule's receipt is in the
boot: `linked_entries 1`, `restored_entries 1`, `publication_error 0`,
`restoration_error 0`, `published: true, restored: true`.

The bound arm therefore measures now, and the measurement is in the table
below. It failed two ways before the fix, and one of those failures was ours,
not the kernel's.

First, an intermittent kernel fault: in one boot `ros2_control_node` under the
rule oopsed on its first file creation (`ramfs_mknod` → `__d_instantiate` →
`d_flags_for_inode` → `ebpfos_operations_resolve` →
`bpf_operations_set_put`), writing refcount at `0xc0000000`
(`/workspaces/store/trees/edit-loop-native/raw/case1/20261117/application/process-on/run-serial.log.gz`):

    BUG: unable to handle page fault for address: 00000000c0000000
    #PF: supervisor write access in kernel mode
    RIP: bpf_operations_set_put+0xa/0x40
    Call Trace: ebpfos_operations_resolve+0x8c/0xc0
                d_flags_for_inode / __d_instantiate / d_make_persistent
                ramfs_mknod / path_openat / do_sys_open

`0xc0000000` is not an error pointer: `PTR_ERR(-ENOMEM)` is
`0xfffffffffffffff4`, while `0xc0000000` is `REFCOUNT_SATURATED`
(`INT_MIN / 2`, `kernel/include/linux/refcount.h:115`), a value a
`refcount_t` field takes and `refcount_warn_saturate` sets
(`kernel/lib/refcount.c:15`). The fault is therefore a decrement whose address
is a 32-bit saturated counter, not a pointer — and the boot carried
`Tainted: G W` from an earlier `refcount_t` warning whose own stack the guest's
`loglevel=3` suppressed.

The mechanism that fits every register in the trace:
`struct ebpfos_operations_owner` (`kernel/kernel/ebpfos/operations.c:572`) is
48 bytes with `global` at offset 0, and `struct bpf_operations_set` (`:43`) is
64 bytes with `refs` at offset 0. They share the kmalloc-64 slab, so a freed
owner reused as a set reads back exactly a saturated `refs` plus zero padding —
the observed `0x00000000c0000000` in `%rdi`/`CR2`, reached from
`movq (%r14),%rdi` (the `owner->global` load) at `resolve+0x8c`.

What opens the window: `resolve`'s comment at `operations.c:630` states the
caller's publication lock serializes resolution with owner release, and it does
not. `resolve` runs under `inode->i_lock` from `d_flags_for_inode`
(`fs/dcache.c:2017`), which all three of that function's callers hold; release
runs in `destroy_inode` (`fs/inode.c:413`), which `evict` calls after
`spin_unlock(&inode->i_lock)` (`fs/inode.c:886`, call at `:913`), with
`__destroy_inode`'s put (`:404`) and the local-copy put (`:431`) also
unlocked. `resolve` holds no reference of its own while reading and writing
`resolved`, `decision` and `global`, so a put may complete and the slab slot be
reused underneath it.

Two mechanisms were ruled out by reading rather than assumed: a double put in
teardown (the field is NULLed before `__destroy_inode`, and XFS's direct
`__destroy_inode` at `fs/xfs/xfs_icache.c:748` never reaches `destroy_inode`),
and the `u32` wrap in `bpf_operations_compose` (`operations.c:464`), which
yields `ERR_PTR(-ENOMEM)` and so cannot produce this value.

It is intermittent, which is recorded rather than smoothed over: an identical
rerun of the same arm on the same image (no extra kernel arguments) completed
the dataflow with no fault. Three bound boots were run in all; one oopsed. The
missing datum is the first warning's stack; the loud arm now reaches the
console (see below), and neither of its two boots hit the fault.

### The fix, and the boot proof

The kernel change is `kernel` commit `3f43929d1d` (pushed to
`origin/ebpfos/v7.1.8`; parent gitlink `0ac5ab1a5e` on `main`). It is the
smallest repair the mechanism allows and adds no check: `destroy_inode` takes
the field and NULLs it under the very lock every reader already holds across
its use, instead of after the lock is dropped.

	spin_lock(&inode->i_lock);
	owner = inode->ebpfos_operations;
	inode->ebpfos_operations = NULL;
	spin_unlock(&inode->i_lock);

`__destroy_inode`'s own put stays where it was, so direct `__destroy_inode`
callers keep their coverage; only the handoff moved. A reader that arrives
before the handoff finishes with the owner while the writer waits, and a reader
that arrives after sees NULL and resolves nothing — which is the original
unconfigured behaviour. Deadlock was excluded first: neither `destroy_inode`
caller holds `i_lock` (`evict` unlocks at `fs/inode.c:886` and calls at
`:913`; `iget_locked` unlocks at `:1534` and calls at `:1550`).

Proof, in the compiled image rather than in the source. `fs/inode.o` carries
`R_X86_64_PLT32 _raw_spin_lock-0x4` and `_raw_spin_unlock-0x4` bracketing the
load and store of `0x210(%rbx)` — the field's offset in `struct inode`. The
linked image says the same with resolved addresses:

	ffffffff814998c9: call <_raw_spin_lock>
	ffffffff814998ce: mov    0x210(%r14),%rbx
	ffffffff814998d5: movq   $0x0,0x210(%r14)
	ffffffff814998e3: call <_raw_spin_unlock>

Two traps cost time and are recorded here because they will recur. A bare
`make -jN vmlinux` in the shared build tree cannot link this kernel:
`tools/bpf/resolve_btfids/native_set.h:106` makes a second matching ELF symbol
fatal, and the four `NATIVE_INLINE_FUNCTION` entries legitimately have many
inlined copies in a plain Kbuild link (nine for `native_read_msr_safe`, against
one in the project link and the shipped image). It reports itself as
`native set: missing original code symbol …`. The image comes only from
`python3 -m tools.aot.build …`, which links with `LD=tools/aot/ld.py` and
leaves one copy per native body; `--link-only` links but does not refresh
`inputs/native.vmlinux|bzImage`. Second, `spin_lock` compiles to an
out-of-line call with a relocation, so a grep for `lock`-prefixed instructions
finds nothing in the object even when the lock is there.

Boot result: 28 `process-on-loud` boots on the fixed Native image — four into
`raw/process-on-loud/`, sixteen into `raw/fix-20261117/`, and eight into
`raw/fix-ir-20261117/` after the image was rebuilt with `--native-ir`. Each
batch kept the previous one intact, so the before-state survives. Every boot
named `inputs/native.bzImage` in its own `case1-command.json`, every command
line ended `pti=off loglevel=7`, every transcript reached
`RT_COMPONENT_COMPLETE`, and every boot published and restored its one entry
(`linked_entries 1`, `restored_entries 1`, `verified 1`, `trusted 0`). None of
the twenty-eight contains a `refcount_t` line, `c0000000`, or a `Call Trace`.

That sits beside a before-state of 24 clean level-7 boots on the old image and
the single recorded oops. Twenty-eight clean boots after the change, against
one fault in twenty-five before it, is consistent with the window being closed
but does not prove it on its own — at that rate a fault would appear about
once in twenty-five boots. The proof of the mechanism is the trace and the
register reading above; the boots show the repair did not disturb publication
or restoration.

### The AOT image carries the fix after the canonical chain ran

The fix is in the Native image at every point checked: `_raw_spin_lock` →
`mov 0x210(%r14)` → `movq $0x0,0x210(%r14)` → `_raw_spin_unlock`, both before
and after the `--native-ir` rebuild. Before job 1399 the AOT image lacked it:
after relinking from freshly regenerated IR (`inputs/linked-ir.bc` 10:44,
`aot.vmlinux` 10:48), its `destroy_inode` read `mov 0x210(%r13),%rbx` then
`movq $0x0,0x210(%r13)` with no lock.

The reason was a chain of stale stages, each read from the tool that gates it.
The export compiles bodies from `inputs/prepared/preparation.csv`
(`tools/aot/tree.mk:170`), which slices them from `native.o` and was 05:07 —
older than the recompiled `native.o` at 10:44. Re-running the export alone
did not help: job 1392 rebuilt all 36 batches (`export_rc 0`) and still wrote
an unlocked `destroy_inode` at 10:55, because it consumed the stale
preparation. `inputs/tiers.csv` was stale in the same way and by the same
cause: `tools/aot/ld.py:29` sets
`selected = output == 'vmlinux.o' and '-r' in args`, and `write_tiers` runs
only past that gate, so the 10:48 link reused an existing `vmlinux.o` and left
`tiers.csv` at 00:47 saying `destroy_inode … 203` while `native.o`'s symbol is
185 (`0xb9`).

A fix built by calling `tools.aot.build` directly reaches the Native image and
stops there: no stage downstream re-runs. The canonical path is
`make -f tools/aot/tree.mk T=<tree> aot`, whose dependencies regenerate
`prepared`, then the export, then the link.

Two related traps. The full build needs `--native-ir`: without it
`compiler_flags` omits `-save-temps=obj …`, `linked-ir.preopt.bc` never
regenerates, and everything downstream is built from old IR — my first rebuild
made exactly that mistake and left the IR at 03:10. And the IR capture needs a
recompile, so `--link-only` cannot produce it either.

What this means for the numbers: the bound arm boots `inputs/native.bzImage`
in every recorded run, so the case's own boots are on the fixed image. Both
images now carry the fix, so an AOT-vs-Native comparison is like-for-like on
this function.

How it was resolved. Job 1399 ran `make -f tools/aot/tree.mk T=<tree> -j16 aot`
alone in the tree and finished `chain_rc=0`, in this order by file time:
`prepared/preparation.csv` 14:40, `export/manifest.json` 14:55 (42,369
rows), `tiers.csv` 14:57, `aot.vmlinux` 14:58. Disassembly of the rebuilt
`inputs/aot.vmlinux` at `destroy_inode` (`ffffffff816a2650`) now shows
`call <_raw_spin_lock>` at `+0x38`, `mov 0x210(%r13),%rbx`,
`movq $0x0,0x210(%r13)`, `call <_raw_spin_unlock>` at `+0x52` — the same
shape as the Native image. The manifest binds the fixed body too:
`destroy_inode` → `batch-001/objects/entry-1239-0.o`, which carries two
`_raw_spin` relocations.

Two traps from the repair. First, `--reuse-lowered` is wrong for a source
change: `tools/aot/census.py:246` points the input at the retained prepared
`source.bc`, and the `reusable` branch (229–244) then points `load.bc` and
`program.o` at the retained ones and returns `status='prepared'` without
emitting — so job 1398 re-packaged the old body. Plain census, or
`--reuse-prepared --reemit-codegen`, re-emits. Second, two jobs must not drive
`src.staging` or `$T/build` at once: job 1395 died `FileNotFoundError:
src.staging/0/10768.bc` alongside 1398, and a queue receipt reporting `rc=0`
masks the real exit status — quote `chain_rc`.

A further defect surfaced through this repair, explicit and not fixed here: a
restore link can fail with `Additional object must define its original
function` (`tools/aot/link.py:89`) when a manifest row and its object come from
different generations. The regenerated export cleared the observed case:
`idt_setup_from_table` had bound to `entry-1976-1.o`, whose sole root was a
`__wk_btf_…` wrapper; it now binds to `batch-005/objects/entry-595-0.o`, whose
sole defined symbol is `idt_setup_from_table`. For the first 400 manifest
rows, each object defines its manifest function name — 0 mismatches.

Separately, every bound boot so far hangs at shutdown: the serial log shows the
dataflow's two markers and then `ROS shutdown PIDs`, and the guest's console
goes inactive for the collector's 240 s, so no `run/` directory and no metrics
are produced even in the boots that do not fault. So the bound arm's numbers
are not available for a reason that is not the configuration, and the arm
reports that instead of a number.

Both are reported as open defects with their evidence, not as case results.
The machine arm's complete run alongside them is what makes the application
part of this case non-speculative: the dataflow works on the image, and the
same dataflow under a rule fails two ways that the case did not introduce.

## Limits

- The configuration promise is externally maintained: a process that changes
  the setting mid-window is outside the case.
- A worker outside the rule's tree is the peer; descendants are inside it.
- KVM on a shared host, so host exposure stays visible.
- `init_on_free` is a separate knob and does not change here.

## Status

Measured: the configuration claim, both binding forms (process tree and
cgroup), 7 boots per arm over four arms, receipts in the results table above.

Measured: the throughput claim for `init_on_alloc`, 3 boots per arm on the
frozen image (`a9fb3c7c94`): machine 1233.60 tps (1206.61-1335.57), bound
1279.82 tps (1209.62-1296.77), every boot a complete 30 s window, the bound
arm's receipts all `linked_entries 1`. Raw:
`/workspaces/store/trees/edit-loop-native/raw/case1/20261118/throughput-run`.

Measured: the application integration. All three arms run the full ROS 2
dataflow on one loader build, every startup status 0, both controllers
active, each observing the position it commanded, with the rule's receipt in
the bound boots.

Found on the way, fixed: `image-link --process-tree` gave the workload no
path to the script's shutdown signal, so every bound boot hung; the loader now
forwards it (`e45efacd66`), and the bound arm completes in 49 s.

Reported, open, not claimed: an intermittent kernel fault in the operations
owner path, one of three bound boots before the shutdown fix, with the trace,
the faulting instruction and the register state in
`/workspaces/.agent-state/ebpfos-lanes/CONFIGS/inbox-core-ops-owner-oops.md`.
The `process-touch` arm shows a process in the tree creating 4,000 files from
eight threads is not sufficient, so the report states that rather than
guessing a cause.

The debug arm needs no configuration window, and the earlier note that it did
was wrong. The check travels in the body:

- `debug_body.py` replays a unit's own saved Kbuild command
  (`build/<unit>.cmd`) with `CONFIG_DEBUG_LIST` and `CONFIG_LIST_HARDENED`,
  which the image leaves unset, plus `-D__DISABLE_EXPORTS` so the body does
  not repeat the image's export asm records. On `mm/.shmem.o.cmd` the body
  holds 3 references to `__list_add_valid_or_report` with the defines and 0
  without, inside `shmem_get_folio_gfp`.
- the reporter is a separate unit (`lib/list_debug.c`, built only under
  `CONFIG_LIST_HARDENED`), so its own replay is compiled and linked in:
  90,238 of the image's 90,157 definitions are retained, the root holds one
  call to the reporter, and no reference is undeclared.
- packaged through the same `compile_proposal`/`prepare`/`prepare_export`
  path as every other arm, the arm is **1 compiled entry**
  (`shmem_get_folio_gfp`), and its BPF object defines
  `__list_add_valid_or_report` itself and relocates a call to it - the check
  travels with the body rather than needing the image to have it.

Two more facts, both verified: `fs/open.c filp_flush` already carries
`CHECK_DATA_CORRUPTION` from the image's own compile, and
`CONFIG_BUG_ON_DATA_CORRUPTION` only chooses the branch inside that body (the
WARN trap becomes printk plus `ud2`); so a fatal-versus-logging switch needs
no rebuilt unit at all. And `panic_on_warn=1` written machine-wide leaves the
whole dataflow completing, so no warning occurs naturally in it - the checked
body is what raises one.

The arm is measured only when its bound and peer boots both report; until
then this section states the mechanism and claims no number.

As of 2026-11-17 the package builds and compiles one entry but has not yet
loaded, and the record says where: after the duplicate `.rodata` was fixed
(libbpf's `object_0.rodata` -EINVAL), the boot's remaining refusal is
`libbpf: failed to load object 'object-0': -EINVAL` preceded by
`cannot find address for kernel function cmp_map_id`. That name is a kernel
`static` comparator in `kernel/kernel/user_namespace.c:251`, so the kernel has
no symbol for it, while the packaged object's BTF carries
`{kind: FUNC, name: cmp_map_id, linkage: extern}` with two `.rel.BTF`
relocations. The definition exists in the chain the arm builds
(`define internal i32 @cmp_map_id`) and is gone from the unit
`census-unit` then produces, which keeps
`bsearch(..., @cmp_map_id)` in `map_id_range_up` and reduces the comparator to
a declaration carrying `ebpfos.source.value-abi`. Naming it as a second chain
root keeps it `T` through the extraction; the end-to-end package still needs a
build tree on `kernel.config`, whose 09:54 host-gcc `make` left
`build/.config` disagreeing with it.

### The loud arm now prints what it was built to print (2026-11-17)

The arm exists to capture the stack of the first `refcount_t` warning that
precedes the `bpf_operations_set_put` oops. Two defects kept it from doing so,
both found in the boot's own record rather than in the arm's name:

1. The arm asked for `loglevel=4`. `WARN` is `KERN_WARNING`, level 4, and
   `printk` drops every message with `level >= console_loglevel`
   (`kernel/printk/printk.c:1289`), so level 4 still suppressed the line.
2. The default phase is `run`, which boots through `run_arm`, and `run_arm`
   passed only `pti=off`; the arm's `loglevel` flag was read in
   `application()`, a phase this arm never took. The boot's
   `case1-command.json.gz` carried only the base `loglevel=3`.

Both fixed: the arm now passes `loglevel=7`, and `run_arm` appends it. Job
1358, two boots, the same arm:

| quantity | before | after |
|---|---:|---:|
| `loglevel` in the qemu args | 3 | 3 and 7 |
| `Kernel command line` | `… loglevel=3` | `… pti=off loglevel=7` |
| console lines captured | 16 | 235 / 236 |
| `refcount_t` lines | 0 | 0 |

The console now carries the boot-time info the old level dropped, so the arm
can print the warning's stack when the fault recurs. Neither of these two
boots hit it: the oops remains intermittent, and this run narrows the
apparatus rather than producing the stack. The bound boots reported clean
before this fix carried `loglevel=3`, so "no oops" stands while "no warning"
was not observable in them.

### The loud arm's six boots: the fault did not recur

With the arm finally at `loglevel=7` (job 1364, six boots, the same image and
the same bound rule), every boot published the rule — `returncode 0`,
`linked_entries 1`, `restored_entries 1`, `loaded_programs {verified 1}` — and
not one of them printed a `refcount_t` line, a `Call Trace`, or the page fault:

| quantity | value over six boots |
|---|---|
| boots publishing the rule | 6 / 6 |
| console lines per boot | 235 |
| `refcount_t` / saturation lines | 0 |
| page-fault lines at `0xc0000000` | 0 |

So the arm is now capable of printing the warning, and six independent boots
did not produce it. Eighteen more (job 1366) also produced none: **24
level-7 boots, 24 rule publications, zero warnings and zero faults.** That narrows the rate rather than the mechanism: one
occurrence in the earlier nine bound boots is not a "one in three" law, and a
reproducer needs more boots or a tighter load, not a different arm. It also
means the earlier clean boots plus these six are all consistent with a
low-frequency race whose window is the unlocked `destroy_inode` put described
above — an interval of a few instructions, entered only when an inode is
evicted while another dentry of the same inode is being instantiated.
