# BusyBox launch halt: complete root-cause chain (24ebda2 gate)

## Observable
`results/selfhost-successor-signed32-24ebda2/` (120s) and
`...-longtimeout/` (600s) reproduce the same state byte-for-byte:
`native_pc=0xffffffff9077f05d`, `bpf_pc=0xffffffff90490ac0`,
`cr2=0x1000026d06dc`, `launch_state=1`, transaction `fuel=249964233`,
`portal_invocations=839`, `depth=4/active=1`. Not slow progress: a real halt.

## Chain
1. Launch enters `__ebpfos_successor_linux_busybox_echo_launch`
   (`0xffffffff90491de8`), which calls `pcpu_setup_first_chunk` then `sched_init`
   (BPF pseudo-calls at +0x50/+0x58). The call lane frames read
   `sched_init -> init_idle -> slab_alloc_node -> indirect_portal_4 -> rq_online_rt`,
   and `dump_stack_lvl` / `print_worker_info` on the path.
2. `print_worker_info` calls `copy_from_kernel_nofault(dst, src, 8)` with
   `src=0x100003763100` — a successor arena-view pointer
   (`RUNTIME_LAYOUT_ARENA_USER_BASE=0x100002000000 + object offset`).
3. Compiled `copy_from_kernel_nofault_allowed` (successor.resolved.ll:57819)
   implements x86's exact check:
   `%5 = add (task_size_max(), 4096)` where the `task_size_max` portal
   (koperation `48036e03...`, body `movabs $0x7ffffffff000,%rax; ret`) yields
   `(1<<47)-4096`; then `icmp ugt %5, src`.
   `src = 0x100003763100 < 0x800000000000` -> `allowed()=false`
   -> `copy_from_kernel_nofault` returns `-34` (ERANGE).
4. That `-34` propagates through `leave()` (recorded at depths 7 and 9,
   portal 49, `first_error_value=-34`) and, as a native-portal status, reaches
   the `ud_root_entry` halt path. `native_pc=0xffffffff9077f05d` is exactly
   `cli; hlt; jmp`:
   ```
   0xffffffff9077f044: cmp $0xfffffff7,%eax   ; -9 NOT_PORTAL
   0xffffffff9077f047: je  0xffffffff9077f070
   0xffffffff9077f049: cmp $0xfffffff8,%eax   ; -8 OUT_OF_FUEL
   0xffffffff9077f04c: je  0xffffffff9077f05f
   0xffffffff9077f04e: call record_native_portal_failure
   0xffffffff9077f05b: cli
   0xffffffff9077f05c: hlt
   0xffffffff9077f05d: jmp  0xffffffff9077f05c
   ```
   CPU0 halts permanently; `publication_cpu_flags=[2,2,2,2]` and no workload
   oracle, so the monitor reports the BusyBox launch stalled.

## Causal chain recap
The primary fault is the *unmapped arena view*: a load from an
`RUNTIME_LAYOUT_ARENA_USER_BASE + offset` pointer takes a page fault because
the arena alias window has no page-table entries. The traversal then enters an
error/dump path whose `print_worker_info` probes that same pointer with
`copy_from_kernel_nofault`; the magnitude-only x86 predicate rejects it
(`src < TASK_SIZE_MAX + PAGE_SIZE`) and returns `-34`. That status becomes the
native-portal status that reaches `ud_root_entry` and halts CPU0. Mapping the
arena view therefore removes both the fault and (because the dump path is no
longer taken) the `-34`.

## Generator gap (as of 24ebda2)
`successor_arena_aliases()` exists and returns 6020 arena aliases
(`0x100002000000+offset -> physical`), and `instantiate_page_tables()` is called
with `[*direct_map_aliases, *arena_aliases]` (runtime.py:6516-6524) -> 18060
composed pages. The `24ebda2` runtime artifact's `page-mappings.ndjson` has
12040 pages with **zero** `successor-runtime-layout-arena` owners: the arena
view `[0x100002000000, ...)` has no page-table entries at all (walking the
image CR3 `0x3763000` for `0x1000026d06dc` yields no PTE).

## Status
Resolved: `59b19ef map-successor-arena-in-hardware-page-tables` added
`successor_arena_aliases()` to the composed alias list. Re-checked against the
generated runtimes:
`runtime-signed32-24ebda2` -> 12040 pages, arena=0;
`runtime-arena-alias-59b19ef` -> 18102 pages, arena=6034;
`runtime-fputfix-pad-depth64` -> 20733 pages, arena=6911.
No gate at or after that commit reproduces `-34`; the newest
(`fputfix-pad-depth64-vfsdiag4`, 08:11) is at `launch_state=2`,
`launch_result=-5`, `cr2=0xffff888001b1bff8`, portal 331, zero traces.
The launch frontier therefore advanced past this blocker to a new one, and the
commits `0d600e0`..`007d1ac` (09:39-10:52) are the ones still ungated.
