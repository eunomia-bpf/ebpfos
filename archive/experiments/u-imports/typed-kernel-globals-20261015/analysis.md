# Real Linux global storage: eight-function PoC

The same-image, sixteen-load KVM pair advances **6 of 8 functions, admits 0
new functions and loses 0**. `wakeup_preempt_idle` remains admitted. Five
advances remove an unresolved function reference left by a private Linux
initializer; `__d_free` advances from an untyped global-pointer argument to
an ordinary NULL rejection. These are scoped compiler results, not a new WK
BusyBox metric or original-body execution.

The complete current storage-class check follows this PoC. The completed WK
003254 measurement has 98 map-value argument failures, 43 scalar access
failures and 40 native pointee failures: **181 functions**. The older roughly
290 and 117 counts identify different measurements; they are not this pair's
denominator. Loops have no new U implementation in this step. PX2's separate
[may_goto workload PoC](../../proto/archive/loops/may-goto-live-loops/README.md) is the next
mechanism handoff.

## Rule and checks

[prepare_global_vars.cpp](../../../../tools/componentizer/native_set/prepare_global_vars.cpp)
already validates allocated native VARs against real ELF objects. Its optional
`--typed-storage` representation describes persistent pointer, integer, enum,
array and union allocations by one complete struct field at offset zero.
The field retains the full original C type, extent, qualifiers and pointer
pointee. Ordinary structs and per-CPU descriptions stay intact. Init/exit,
TLS, external and unsized allocations are excluded. No payload or native
function prototype is replaced. The final relink compares **all 21,854
native FUNC graphs / 41,337 reachable type pairs: zero mismatches**, including
declaration tags. Linux resolves the resulting BTF IDs during its final link.

The new C++ [typed_kernel_globals](../../../../tools/componentizer/native_set/typed_kernel_globals.cpp)
PoC tool imports source globals as external `.ksyms` references to these real
allocations. It requires a unique persistent VAR, complete physical and source
layout agreement, and unique actual ELF storage for private symbols. It
refuses uncomposed variable contracts and mismatches. Every consumer uses the
normal verifier: the rule adds no trusted, non-null or lifetime annotation,
no store permission and no source NULL fact. This is a storage rule independent
of which functions consume the object.

A previously proven boot-capture cell can reference its original pointer
variable only when that actual allocation is immutable after boot, all uses
are reads and there is no second source allocation. `__dentry_cache` satisfies
that condition. A mutable variable is not interchangeable with a patched
instruction's captured value. The tests preserve this distinction.

Binding is placed **after assembly lowering, before O2**. Assembly lowering
still needs the original initializer evidence for GS/current-task effects.
Source-only initializer cycles remaining after binding become non-emitted
witnesses only when unreachable from every executable operand and every live
initializer. Opaque assembly prevents that retirement. No executed operand or
Linux initialization is replaced by a guessed value.

The standalone tool is an opt-in PoC, not yet the WK default pipeline. Use
`relink_registered_image.py --typed-globals` with its matching encoder and
run `typed_kernel_globals input.bc matching-vmlinux output.bc` after assembly
lowering. The archived scripts record exact commands. A typed representation
refusal remains explicit; coverage is not claimed for every source global.

## Original-function results

| Function | Before | After |
| --- | --- | --- |
| flush_thread | private initializer's unresolved do_no_restart_syscall | untrusted perf_event argument, instruction 7 |
| unshare_fd | same unresolved initializer reference | untrusted files_struct argument, 18 |
| __do_wait | same unresolved initializer reference | synthetic wait_opts caller is map memory, 2; root not checked |
| wakeup_preempt_idle | admitted | admitted |
| invoke_rcu_core | same unresolved initializer reference | cpumask variable-offset access, 14 |
| perf_event_task_tick | same unresolved initializer reference | untrusted perf context argument, 61 |
| __d_free | scalar-only pointee requirement, 11 | possibly NULL kmem_cache argument, 11 |
| __d_instantiate | pointer-store destination not writable, 53 | same rejection, 53 |

Four emitted private Linux objects in the controls (`tasklist_lock`,
`__cpu_online_mask`, `use_softirq`, the captured cache pointer) become zero in
the candidates. Synthetic entry scalar/map fixtures remain synthetic.
`__do_wait`'s real `tasklist_lock` is now typed kernel storage; its remaining
map argument is produced by the load fixture, not by that Linux global.
`__d_free` loads `ptr_or_null_kmem_cache` from the real cache cell, instead of
loading a scalar from a map. The NULL rejection is retained deliberately.
V keeps loaded-pointer lifetime, NULL and argument-producer obligations.

`pcpu_next_md_free_region` and `pcpu_chunk_refresh_hint` are not rerun here.
The former admitted in V's prior scoped read rule; containing WK acceptance
is separate. The latter's last recorded stop is its native pcpu_chunk pointee
contract at 35. Neither receives a new verdict from this PoC.

## Evidence and limits

Raw output: `results/u-kernel-globals-poc-20261015/`, including the final
`original-group8-serial.log.gz`, sixteen `scope-*.json.gz` and
`scope-*.verifier.gz`, command hashes, source/product bitcode and tables.
[functions.csv](functions.csv) carries paired ELF/authority/input hashes;
[storage.csv](storage.csv) retains all bindings and refusals;
[counts.csv](counts.csv) and [identities.csv](identities.csv) are the small
extracts. No verifier log is full.

One real four-vCPU/4-GiB KVM guest loads both arms through the retained WK
loader. It reports Linux **7.1.8 #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026**.
The image is a BTF relink of P's native-data image (original checker source
`215e4ffe8`), using its **exact retained machine object** and custom pahole
encoder. Native registrations, code, verifier rules and budgets are unchanged;
this is not a pristine upstream image. BPF compiler is LLVM **18.1.3 / v3**.
Full executable/image/tool hashes are in identities.csv and raw commands.
The current kernel checkout has later unrelated work; it is not the checker
identity of this reused machine object.

Seven source units are selected directly from canonical linked IR before
KOperation lowering. `__d_free` uses the WK035022 prepared source unit so its
whole-image boot-capture proof survives; it has no KOperation. This input mix
is explicit in functions.csv, with identical source per arm and real direct
callees retained. No earlier WK admission delta is attributed to this pair.
Earlier prepared-source trials in `before-fresh-originals/` had two stale
numeric KOperation IDs after the image's BTF relink. They are excluded from
the final counts. Fresh original-source lowering binds those two bodies to
the matching image; no emitted bytecode is patched.

Host controls: five storage representations; all eight source test functions
compare unchanged with llvm-diff, including reads and writes; three layout
refusals; four boot-capture cases; four initializer-cycle cases; exact repeat
application; zero trust tags added. The 59 existing global-identity controls
also pass. Host controls are diagnostics, not KVM execution. The paired
original loads establish verification progress only: no original function is
attached or executed. No whole-image eBPF batch was run.

The first unsupported system-pahole attempt, distinct unmeasured encoder
attempt, too-early binding failures, stale-ID trials and their correction are
retained separately in raw output. They receive no positive verdict. The
owned build stays below 2 GB and is reduced/retired after the pushed step;
compressed raw remains available.

After `38db7b82c` was pushed, 36 archived ELF/table/tool/image members were
hash-checked and the PoC build was deleted. [retirement.csv](retirement.csv)
records bytes removed. Only matching image/tools needed for the full181
check were copied into the next scoped build; raw output is retained.
