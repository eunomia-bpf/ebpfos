# Isolation of the `__rmqueue_pcplist` fault in the case3 candidate

Question: what does the allocator fault in jobs 1619/1620 depend on? Item5
(todo line 276) records the same Native signature from 2289. This file
separates the possible causes from retained raw logs only: nothing rebuilt, no
guest run for it.

## Both arms fault in the same place, by different routes

| | Native 1619 | AOT 1620 |
|---|---|---|
| RIP | `__rmqueue_pcplist+0x7eb/0x930` | `__rmqueue_pcplist+0x332/0xaf0` |
| registers | `RDX=0`, `RSI/R14=dead000000000122/100`, `CR2=0x8` | `RCX=dead000000000122`, `RSI=0`, `CR2=0x8` |
| kernel stack | `get_page_from_freelist → __alloc_frozen_pages_noprof+0x108 → get_free_pages_noprof → copy_table → ebpfos_ptview_bind → ebpfos_rule_bind_view → task_rule_resolve → do_syscall_64` | `get_page_from_freelist → .__bpf_native___alloc_frozen_pages_noprof_0_1+0x164 → __pmd_alloc → .__bpf_native_copy_page_range_4_4+0x209 → .__bpf_native_dup_mmap_4_1+0xb6 → copy_mm → copy_process → kernel_clone → __x64_sys_clone` |
| user syscall | loader's own `do_syscall_64` | `clone` (`ORIG_RAX 0x38`) |

Native reaches the allocator through the per-mm view bind; AOT reaches it
through a fork whose `dup_mmap`, `copy_page_range` and allocator bodies are
themselves published (`.__bpf_native_*`). Same symptom, two callers.

## The faulting instruction is a `list_del` of an already-unlinked page

Bytes at the fault decode as

```
lea  rax,[rcx-0x8]     ; &page->pcp_list
mov  rdx,[rcx]         ; page->pcp_list.next
mov  rsi,[rcx+0x8]     ; page->pcp_list.prev
mov  [rdx+0x8],rsi     ; <-- fault, RDX=0
```

`__rmqueue_pcplist` (`mm/page_alloc.c:3302`) does exactly
`page = list_first_entry(list, struct page, pcp_list); list_del(&page->pcp_list);`.
With `next = 0` and `prev = LIST_POISON2` the page was already unlinked: a
per-CPU list holds a page that was freed once before.

## What it depends on

1. **Not the entry count.** Final `linked` values across retained logs are 1
   (54 runs), 48 (1), **514 (2)**, 614 (16) and 1334 (1). Only the two 514
   runs faulted, and a 1334-entry publish
   (`usecase-applications/20261125-will-case5-mm-aot-view-02`) ran clean on
   the same AOT image.
   For the record the 514 is fully accounted for: the package has 1026
   `image.tsv` rows (518 text, 508 table-only), the loader loads 1021 lines
   (950 distinct program names, plus the `map_create` holder's own
   publication), 4 text entries never load
   (`__update_load_avg_cfs_rq`, `clock_was_set`,
   `force_compatible_cpus_allowed_ptr`, `timekeeping_notify`), and
   518 - 4 = 514 publish. All are `trusted`; none is `verified`.
2. **Not "any package with an allocator entry".** The 16 clean 614 runs are
   ext4, whose `image.tsv` has zero entries named `__rmqueue_pcplist`,
   `__alloc_frozen_pages_noprof`, `get_page_from_freelist` or `__free_pages`.
   The clean 1334 run loads none of those six names either.
3. **The component that replaces `sys_call_table` carries the allocator that
   publication itself calls.** In the case3 candidate,
   `component-733/component.json` is `id: operations:sys_call_table`,
   `kind: operations`, 1484 members, and `__alloc_frozen_pages_noprof`,
   `__free_pages` and `___free_pages` are members of it
   (`get_page_from_freelist` is not a member; it appears in the component
   text only inside a source-path string). Both fault stacks pass through
   `__alloc_frozen_pages_noprof`, so the allocation that installs the view can
   be performed by code that the same view is publishing.
   An operations component contributes no `image.tsv` rows: it publishes
   through BTF method slots (`populate_image_tables`, `image_link.c:455`), and
   `operations:sys_call_table` is the only one of the 54 operations
   components whose 369 declared syscall entry points appear as zero
   `image.tsv` rows. Its 1,484 members, allocator included, are therefore
   reached through the operations object, not through the task-entry table.

4. **The scope flag selects the only path that binds per-call.** Clean runs
   publish with `--cgroup` (`driver-upgrade/network.py:513`,
   the clean 1334 run's `launch.sh:33` uses
   `--cgroup /sys/fs/cgroup/case4-nginx`). Case3's command uses
   `--loop-mode workloads`, and `bound_loop_command` (`run.py:64`) adds
   neither `--process-tree` nor `--cgroup` for that mode, so publication goes
   through `image_link.c:1033 rt_entry_objects_link` →
   `BPF_LINK_CREATE(BPF_TRACE_ENTRY)` and every subsequent syscall passes
   `task_rule_resolve` (`rule_tasks.c:48`), which under
   `CONFIG_EBPFOS_AUTOBIND=y` calls `ebpfos_rule_bind_view` →
   `ebpfos_ptview_bind` → `copy_table` → the allocator.

So the combination unique to this configuration is: the plain entry scope, on
the package whose `operations:sys_call_table` component carries the page
allocator, with the fork path published as well.

## Limits

- This names the configuration and the participating bodies, not the exact
  double-free site. The next step is a published-body check of the pcp/free
  path (`__free_pages`/`___free_pages` are also members of that component),
  not another whole-package run.
- `ebpfos_ptview_compose` (`ptview.c:210`) has a path worth reading while
  doing that: its `alloc_page` failure branch calls `ebpfos_ptview_put(result)`
  before `result` is added to `text_views`, relying on the `list_empty` guard
  in `put`. Treat as a candidate, not a cause.
- Only retained logs were read; no guest was run for this file.

## Where each number comes from

- `linked` counts: last value per run over every `*serial*.gz` and
  `kernel.log.gz` under the shared tree's `raw/`.
- Traces and registers: `raw/realtime/20261125-will-ros2-qualify-{native,aot}-r2/pilot-*/run-serial.log.gz`.
- Clean 614: the sixteen `raw/driver-upgrade/*/guest-serial.log.gz`.
- Clean 1334: `raw/usecase-applications/20261125-will-case5-mm-aot-view-02/`
  (`run-serial.log.gz`, `launch.sh:33`).
- Component membership: `candidate/component-733/component.json` and
  `candidate/catalog.json`.