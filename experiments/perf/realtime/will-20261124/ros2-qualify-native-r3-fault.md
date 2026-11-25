# ROS2 Native qualification r3 (job 1637): the guest page-faults inside a rule bind

Job 1637 ran the Native ROS2 load pilot against the re-produced candidate
(`final-real-components/loop/candidate`). It returned 1, and the reason is a
guest kernel oops, not a driver or pipeline error.

## What the guest reported

`.../raw/realtime/20261125-will-ros2-qualify-native-r3/pilot-native/run-serial.log.gz`,
line 3650 onward:

```
BUG: kernel NULL pointer dereference, address: 0000000000000008
#PF: supervisor write access in kernel mode
Oops: 0002 [#1] SMP
CPU: 0 PID: 2648 Comm: busybox Not tainted 7.1.8+ #1 PREEMPTLAZY
RIP: 0010:__rmqueue_pcplist+0x7eb/0x930
RSI: dead000000000122   R14: dead000000000100
Call Trace:
 get_page_from_freelist
 __alloc_frozen_pages_noprof
 get_free_pages_noprof
 copy_table
 ebpfos_ptview_bind
 ebpfos_rule_bind_view
 task_rule_resolve
 do_syscall_64
```

`dead000000000122` is `LIST_POISON2` with the low bits altered by an offset
add — the store `mov [rsi+8], rdx` writes *through* a poisoned list node while
the page allocator is splicing a page in. So the freelist the allocator walked
had a freed node still linked.

The write is not the allocator's own bookkeeping: the stack puts it inside
`copy_table` ← `ebpfos_ptview_bind` ← `ebpfos_rule_bind_view` ←
`task_rule_resolve`, i.e. inside the rule bind that runs on a syscall
(`ORIG_RAX 0x111`, `getppid`). The guest dies before the workload finishes:
`RT_COMPONENT_COMPLETE` appears 0 times in 3,707 serial lines, which is why
`tools/kvm_guest` raised `run guest incomplete`.

## Where in the sequence

| event | value |
|---|---|
| last complete load | `loaded SEQ_printf trusted 1768`, `jit ... 30,291 B` |
| verified / trusted / native | 1,605 / 0 / 0 |
| reported pipeline bugs | 150 (counted down from 175 during loading) |
| `control_ns publish` | 196,607,316 |
| `control_at_ns publish` | 216,251,125,463 → 216,447,732,779 |
| `linked` | 514 |
| crash | immediately after, on the first bound-syscall of the pilot |

So publication itself completed — 514 entries linked, a 196 ms publication
window — and the fault is on the first syscall that resolves a rule through
the bound view.

## Reading

- This is a real kernel defect reproduced by the re-produced candidate, in the
  entry/view bind path (`ebpfos_ptview_bind` → `copy_table`), not in the
  component composer.
- It is not the `component-733` ABI mismatch: that one stops composition of
  the system-call-table component and produces no object; this one loads 1,605
  definitions and faults at run time.
- 150 pipeline bugs are counted by the guest's own loader statistic during
  this image's load; they are the producer-side count, reported as observed,
  and are not this failure's cause (loading completed past them).

## What is still needed

Same-run AoT evidence (job 1639 was running when this was written) decides
whether the fault is Native-only or common to both images. Either way the
publication is exercised and the fault is in the bind path, which is what the
qualification run exists to find.

## Limits

- One run, one arm, one host minute-set; the fault is deterministic in this
  run (`CR2 0x8`, poisoned node), but no second run confirms repeatability yet.
- The serial log is the guest's own console; no host-side symbols were added.
- Raw files stay in place; nothing was rebuilt.