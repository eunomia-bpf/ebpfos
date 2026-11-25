# Isolation of the `__rmqueue_pcplist` fault in the case3 candidate

Question: what does the allocator fault in jobs 1619/1620 (and 1625) depend on?
Item5 (todo line 276) records the same Native signature from 2289. Everything
below comes from retained raw logs and the frozen images; nothing was rebuilt
and no extra guest was run for this note beyond the three recorded jobs.

## Same symptom, three different callers

| | 1619 Native | 1620 AOT | 1625 Native, `process` scope |
|---|---|---|---|
| RIP | `__rmqueue_pcplist+0x7eb` | `__rmqueue_pcplist+0x332` | `__rmqueue_pcplist` (same `CR2=0x8`) |
| how the kernel got there | `task_rule_resolve → ebpfos_rule_bind_view → ebpfos_ptview_bind → copy_table → __alloc_frozen_pages_noprof` | `clone → copy_process → copy_mm → .__bpf_native_dup_mmap_4_1 → .__bpf_native_copy_page_range_4_4 → __pmd_alloc → .__bpf_native___alloc_frozen_pages_noprof_0_1` | `do_exit → __mmput → exit_mmap → unmap_vmas → __zap_vma_range → __tlb_remove_folio_pages_size → get_free_pages_noprof` |
| registers | `RDX=0`, `RSI/R14=poison`, `CR2=0x8` | `RCX=poison`, `RSI=0`, `CR2=0x8` | `CR2=0x8`, then `Fixing recursive fault but reboot is needed!` |
| published count | 514 | 514 | 514 |

The faulting instruction is a `list_del` whose neighbour is NULL: bytes
`48 8d 41 f8 | 48 8b 11 | 48 8b 71 08 | 48 89 72 08` decode to
`lea rax,[rcx-8]; mov rdx,[rcx]; mov rsi,[rcx+8]; mov [rdx+8],rsi` with
`RDX=0`. `__rmqueue_pcplist` (`mm/page_alloc.c:3302`) does exactly
`list_del(&page->pcp_list)` there, so a per-CPU page list held an
already-unlinked page.

## What it does not depend on

- **Not the entry count.** Final `linked` across retained logs is 1 (54 runs),
  48 (1), 514 (3), 614 (16), 1334 (1). Only the 514 runs faulted; a
  1334-entry publish on the same AOT image was clean.
- **Not the loader scope.** The recorded launch scripts show 1619 publishing
  with `--cgroup /sys/fs/cgroup/realtime-shared`
  (`pilot-native/after-map-create.sh:37`), 1625 with `--loop-mode process`
  (`BPF_KERNEL_RULE` process bind), and 1620 the AOT `--cgroup` path. All
  three fault. My earlier reading — that clean runs were `--cgroup`-only and
  the fault was specific to a cgroup-less entry path — was wrong; 1625
  refuted the scope hypothesis outright, and the launch scripts refute the
  premise it rested on. See "Refuted" below.
- **Not "any package with an allocator entry".** The 16 clean 614 runs are
  ext4 (`image.tsv` has no row for `__rmqueue_pcplist`,
  `__alloc_frozen_pages_noprof`, `get_page_from_freelist` or `__free_pages`).
  The clean 1334 run's loaded set (1368 distinct names) contains
  `get_free_pages_noprof` once but none of the four above, and its package
  `image.tsv` has no row for them.

## What it does depend on

1. **The Native stack is in stock text; the AOT stack is in the image's
   compiled native set.** `.__bpf_native___alloc_frozen_pages_noprof_0_1`,
   `.__bpf_native_dup_mmap_*` and `.__bpf_native_copy_page_range_*` are
   defined in `inputs/aot.vmlinux` (2, 15 and 47 symbols respectively) and
   absent from `inputs/native.vmlinux` (0 each). So on AOT the allocator,
   `dup_mmap` and `copy_page_range` bodies execute from the image's compiled
   text; on Native the same names resolve to stock text. This is why the two
   stacks differ while the symptom is identical.
2. **Exactly one component in the package carries the allocator body, and it
   is the operations component for `sys_call_table`.**
   `catalog.json`'s `operations:sys_call_table` (`component-733`) is the only
   component with `__alloc_frozen_pages_noprof` among its members (1 of 741;
   zero components import it). It also lists `__free_pages` and
   `___free_pages`, and its 1484 members include the whole page/slab free
   path. `get_page_from_freelist` is not a member; it appears in the
   component's text only inside a source-path string.
   It is also the only one of the 54 operations components whose 369 declared
   syscall entry points contribute zero `image.tsv` rows: operations
   components publish through BTF method slots (`populate_image_tables`,
   `image_link.c:455`), so their members are reached through the operations
   object rather than the task-entry table.
3. **That component's own compose was recorded as a pipeline bug.** Its
   `producer-failures.json` entry is `stage: producer_error`,
   `reason: compose: pipeline bug`, and `component-733/` retains
   `compose.pipeline-bug.json` with
   `Could not open input file: .../units/0_27098/lowered.bc`. The recorded
   cause is an absent input set, not a compiler refusal:
   `reader-1530/syscall-holder-inputs.csv` lists all 1484 member inputs and
   records 804 of them absent and 680 present, with an explicit
   `additional-units-request.txt` restore request outstanding. The shipped
   `object-733.o.gz` that the image links is correspondingly partial: 207
   defined functions (the two `timekeeping_syscore_*` entries, `printk`
   helpers, a 24-byte `__free_pages`) but **zero** `__x64_sys_*` symbols,
   while the catalog declares 369 syscall entry points; it also does not
   define `__alloc_frozen_pages_noprof`, even though the catalog lists that as
   a member. So the catalog's member list is a source-level declaration, and
   the object is a partial build of it. Only two `__x64_sys_` names are loaded at
   runtime (`__x64_sys_stime`, `__x64_sys_nice`), and both come from other
   function components.
   So the package ships an operations object whose declared task-entry set is
   not in it, for the one component that also carries the allocator used to
   install views.
4. **The 369 missing entries are exactly part of the 804 absent inputs.**
   Joining `catalog.json`'s `entry_points` of `operations:sys_call_table`
   against `reader-1530/syscall-holder-inputs.csv`: all 369 declared syscall
   entries have `exists=False`, none has `exists=True`, and none is outside
   the 1484-row list. The shipped object defines zero of them. So the
   component's syscall surface is missing because its inputs are missing, and
   the object that the image links is a partial build of that component.

## Refuted by experiment

I first predicted from the clean runs that the plain entry path was the
discriminator, and that case3 published without `--cgroup`. Both halves were
wrong: the case3 launch script publishes with
`--cgroup /sys/fs/cgroup/realtime-shared`, and job 1625 (`--loop-mode
process`, Native, same package and 4 GiB/4 vCPU,
`bootstrap-controls/qualification-r2-plan.json`) faults too, in `exit_mmap`
during teardown of a published mm. So cgroup, process and AOT-cgroup
publication all reach the fault; the scope flag selects a caller, not the
fault.

## Limits

- This names the participating bodies and the one suspicious component; it
  does not prove the double-free site. The two live candidates are (a) the
  operations component publishing an allocator whose own text installs the
  view, and (b) `ebpfos_ptview_compose`'s `alloc_page` failure branch
  (`ptview.c:232`) calling `ebpfos_ptview_put(result)` before `result` is
  added to `text_views`, relying on the `list_empty` guard in `put`.
- The missing entries are now joined to the missing inputs, but the causal
  step from "partial operations object" to "double-freed page" is not proven.
  A next check is whether the object registers its operations table with only
  the two `timekeeping_syscore_*` methods while the view expects 369, or
  whether the allocator member is the same partially built body.
- No guest was run for this note; the three job records are the evidence.

## Where each number comes from

- `linked` per run: last value from every `*serial*.gz` and `kernel.log.gz`
  under the shared tree's `raw/`.
- Traces, registers: `raw/realtime/20261125-will-ros2-qualify-{native,aot}-r2/pilot-*/run-serial.log.gz`
  and `...-native-procscope/pilot-native/run-serial.log.gz`.
- Clean 614: sixteen `raw/driver-upgrade/*/guest-serial.log.gz`.
- Clean 1334: `raw/usecase-applications/20261125-will-case5-mm-aot-view-02/`
  (`run-serial.log.gz`, `launch.sh:33`) with package
  `raw/case5-view-20261123/prepared/plan-000/`.
- Component membership and compose failure:
  `candidate/catalog.json`, `candidate/component-733/`, `candidate/producer-failures.json`.
- Image symbols: `nm inputs/aot.vmlinux`, `nm inputs/native.vmlinux`.