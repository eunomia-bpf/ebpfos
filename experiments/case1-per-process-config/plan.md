# Case study 1: per-process kernel configuration

Question (docs/case-studies.md §1): a configuration that Linux can only hold
machine-wide is bound to one process, while every other process keeps the
machine's own value. The measured claim is the case's own: **the chosen
process gets its configuration, and the other processes' throughput and
latency stay at the values they have under their own best whole-machine
configuration.**

## What is new, and what is reused

New: the case's claim and its runner. Reused, with no second implementation:

- codegen: `experiments/usecases/uc1-specialized/codegen/e2-whole-chain/source.py`
  (`generate`, `package`, `admit`, `preflight`). Its generator is
  `tools/componentizer/component_link/version_object.cpp`, which already
  substitutes a stated scalar argument (`--constant-argument=FUNCTION:INDEX:VALUE`)
  and a stated immutable pointer field (`--constant-field=...`) into an
  unmodified source body and keeps the entry ABI.
- binding: `runtime/link/image_link.c` `--process-tree PID` (through
  `bpf_kernel_rule_task_under`) and `--cgroup PATH`
  (`rt_process_rule_create` / `rt_cgroup_rule_create`). The kernel keeps every
  published rule in `rule_links` and evaluates each one per call
  (`kernel/ebpfos/kernel_rule.c` `ebpfos_rule_resolve`); `ebpfos_rule_selected_bindings`
  applies every rule whose program selected a version, so a machine-wide rule
  and a process rule for the same target coexist. `rule_targets_overlap` is
  defined and never called, so overlap is admitted, not rejected.
- measurement: `tools/kvm_guest.guest` for the boot, and `resources/csv` of the
  experiment for the timing table.

## Configurations

The case allows only configurations that change code and not shared-data
layout (docs/case-studies.md: the level of "same source, different compile").
Two candidates, both real operator-facing knobs:

| Knob | Machine-wide today | Per-process here | Body |
|---|---|---|---|
| `init_on_alloc` | boot parameter / `CONFIG_INIT_ON_ALLOC_DEFAULT_ON`, whole machine | the allocation path of one process | `mm/page_alloc.c` `post_alloc_hook`, whose `init` comes from `want_init_on_alloc(gfp_flags)` (`include/linux/mm.h`) |
| `vm.mmap_min_addr` | sysctl, whole machine | one process (the Wine 16-bit case) | `security/min_addr.c` `mmap_min_addr`, read on the mapping path |

The configuration is frozen into the body the way the generator does it: the
statically-known value becomes a constant in that body, and the process rule
binds that body to the chosen process tree. The whole-machine rule keeps the
unmodified body. Nothing is inserted on the call path
(`docs/design/verifier-scope.md`): the choice is which body the target
address holds, resolved by the rule, not a branch added to the source.

## Arms

Five arms, one boot each, rotated:

1. `native` — the Native kernel, both knobs at the machine value.
2. `machine-on` — the AOT image, the knob on for every process.
3. `machine-off` — the AOT image, the knob off for every process.
4. `process-on` — the AOT image with the knob off machine-wide, `--process-tree`
   binding the knob-on body to the selected worker's tree.
5. `process-on-cgroup` — the same with `--cgroup`, which is what a container
   owner would use.

Arms 2 and 3 are the case's own controls: they are what Linux gives today.

## Workload

Two workers on the same data, in the same boot, alternating timed windows,
as uc1 already does (one frozen static executable, descriptors and mappings
prepared before selection, results over shared atomic memory):

- `selected` — the process whose configuration is bound; its measured result
  must show the bound configuration's effect.
- `peer` — an unbound process doing the same work; its throughput and latency
  must match the machine-configuration arms (2 or 3), which is the case's
  "the others keep their own best machine configuration" clause.

The workload is allocation-heavy and zero-sensitive for `init_on_alloc`
(repeated allocate/free of a page working set with a read-after-free check),
and mapping-heavy for `mmap_min_addr` (repeated `mmap` at a low hint, which
fails under the machine value and succeeds under the relaxed one).

## Debug case (the same runner, second claim)

`lockdep` cannot be flipped at run time, so this part uses the same mechanism
with a body whose configuration value is the check's enable flag: the
`process-on` arm binds a checking body to the inspected process only. Claim:
only the inspected process pays the cost (measured against its peer), and a
deliberate violation in it is caught while the kernel keeps running — no
reboot, so the state accumulated over the run survives.

## Numbers and statistics

- per worker: complete operations, wall ns/op (median, IQR, min/max), and the
  case's zero-check result;
- the case's claim is the pair (selected moves toward the bound value) and
  (peer within the machine arm's own spread), reported as a ratio with its
  intervals, never as a single point;
- arms rotate over the boots so history does not favour either side; the
  within-boot windows are not independent image repetitions (uc1's rule).

## Limits to keep visible

- An externally maintained configuration promise, not a statically inferred
  one: a process that changes the knob's underlying state mid-window is out of
  scope and the runner says so.
- A worker's descendants inherit the tree rule only through
  `bpf_kernel_rule_task_under`; a process outside the tree is the peer.
- KVM on a shared host, so host exposure stays visible in every table.
- `init_on_free` is a separate knob and is not changed here.

## Preconditions checked before any run

1. `--constant-argument` on a real prepared body produces a different body
   (the generator's own log line `ASSUMED_ARGUMENT`).
2. Both variants are admitted by the verifier at the tier the case needs;
   a rejected body is reported, and the arm falls back to the trusted tier
   with the rejection recorded, as uc1 did.
3. Two rules over one target coexist: the machine rule plus the process rule,
   with the selected process taking the process body and the peer the machine
   body in the same boot. The existing KVM test
   `runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions` already
   shows per-thread versions of one target in one boot; the case's own check
   repeats it for a configuration-differing pair.
## The knob and why it changed

The first choice was `init_on_alloc`'s effect on `prep_new_page`. Its result
is invisible from userspace: an anonymous mapping carries `__GFP_ZERO`, so a
block arrives zeroed whether the knob zeroed it or `__GFP_ZERO` did. With the
image value off, 20,000 rounds reported a zeroed block every time on both
arms.

The knob is now `vm.mmap_min_addr`, read on the mmap path by `cap_mmap_addr`
(`security/commoncap.c`, in the prepared set). A process that drops
`CAP_SYS_RAWIO` sees the value directly: mapping page 0 is refused at the
image's 4096 and allowed at 0. The two bodies differ in exactly one
instruction:

    %2 = icmp ugt i64 4096, %0      ; the image value
    %2 = icmp ugt i64 0, %0         ; the bound value

## The debug arm

A second arm binds a debug check to one process. The intended switch was
`debug_locks` (the lockdep switch `lockdep_enabled()` reads,
`kernel/locking/lockdep.c:118`).

Checked against the image, this arm cannot run on the current build:

- `kernel.config` (rung 04-isolation) has `# CONFIG_DEBUG_LOCK_ALLOC is not
  set`, `# CONFIG_DEBUG_MUTEXES is not set`, `# CONFIG_DEBUG_LIST is not set`,
  `# CONFIG_PAGE_POISONING is not set`, `# CONFIG_KFENCE is not set`,
  `# CONFIG_DEBUG_ATOMIC_SLEEP is not set`, `# CONFIG_FAULT_INJECTION` absent.
  So the mutex path carries no compiled-in check to enable: `MUTEX_WARN_ON`
  (`kernel/locking/mutex.c:159`, `lock->magic != lock`) is inside
  `#ifdef CONFIG_DEBUG_MUTEXES`.
- Folding `debug_locks` into `__mutex_lock`'s chain with
  `--constant-global=debug_locks:1` is accepted (`ASSUMED_GLOBAL debug_locks
  1`) and does change the body, but only at `debug_locks_off()`'s own
  definition: the chain's two calls are from `switch_mm_irqs_off` and
  `vpanic`, neither of which is a per-process cost the case can measure.
- `might_sleep()` does not read `debug_locks` at all (`__might_resched`,
  `kernel/sched/core.c:9156`, is gated by `CONFIG_DEBUG_ATOMIC_SLEEP`).

What the arm needs, therefore, is a build with one of those options on and a
rebuilt `native.vmlinux` — a `kernel.config` change, which replaces the one
image every other lane is measuring until the 2026-11-20 12:00 freeze. The
arm runs after the freeze; it is recorded as open, not claimed.

The arm's design once the build has the check: the same two shells and
`--process-tree` as `process-on`, the body folding the check's switch to
"on", and a workload that raises the check deliberately. `panic_on_warn`
(`kernel/panic.c:64`, a plain `__read_mostly int`, folded into `__warn`'s
chain) gives the arm its reading: under the bound body the selected
process's warning is fatal for the guest, while the machine-value arm only
logs the same warning.

## Application integration

The ROS 2 dataflow already used by `experiments/perf/realtime/run.py`
(`ros2_control_node`, the controller manager, `/joint_states`) is the
application surface, with its payload from
`experiments/perf/attribution/applications.py:ros2_runtime_files`. One node
runs under `--process-tree`, so the case's claim is read on a real dataflow
at full length rather than on a synthetic loop.
