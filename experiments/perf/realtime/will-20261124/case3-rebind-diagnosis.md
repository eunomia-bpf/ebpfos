# Case 3 diagnosis: the rebind path skips the lazy-borrower drain

Jobs 1637 (Native), 1639 (AoT) and 1640 (the 40 timed arms) all failed in the
page allocator inside `copy_table`, on two images and two candidate products
(5 reproductions: 1619, 1620, 1637, 1639, 1640-00). This record names the
defect and carries the patch, so the qualification can be re-queued from a
known cause rather than retried blind.

## The failure, restated

```
BUG: kernel NULL pointer dereference, address: 0x8
RIP: __rmqueue_pcplist
  get_page_from_freelist <- copy_table <- ebpfos_ptview_bind <- ebpfos_rule_bind_view
RSI/RCX = dead000000000122 (list poison), CR2 = 0x8
```

`copy_table` is a plain `__get_free_page(GFP_KERNEL)` caller, so the fault is
not in the copy itself: the allocator walks a free-list node that is already
poisoned. Something freed a page that a per-mm page-table copy still
referenced.

## Why it is the *rebind*, not the first bind

The guest serial for 1637 shows two binds before the crash:

```
loading object-0.o.gz ... functions verified 1 ... linked 1
... object-739 ... etc ...
control_at_ns publish ... linked 514
BUG: ...
```

Bound 1, then bound 514, then the fault. The qualification exercises the rule
resolution path, so `ebpfos_ptview_bind` runs again for each selection change
(`kernel_rule.c:230` → `ebpfos_ptview_bind`).

## The defect

`ebpfos_ptview_bind` (`kernel/ebpfos/ptview.c:312`) drains lazy borrowers from
other CPUs only on the first bind:

```c
if (next && !old) {
    WRITE_ONCE(mm->context.ptview, next);
    on_each_cpu_mask(mm_cpumask(mm), evict_lazy_borrower, mm, true);
}
```

A **rebind** (`old != NULL`) takes a different path with no drain at all: it
restores `old`'s root slots, installs `next`'s, flushes, and calls
`free_mapping(old)`, which frees every page-table copy `old` owned. A CPU that
is still lazily borrowing this mm — `cpu_tlbstate_shared.is_lazy` set, walking
`mm->pgd` — can therefore read the copies at the same moment they are freed and
reused, which is exactly a poisoned freelist node reached from
`copy_table`'s own page allocation.

The first bind is protected because it marks a formerly-global mm private
before draining; the rebind replaces the very slots a borrower would walk, so it
needs the same drain, and does not have it.

## The patch

```diff
- /* A kernel thread may already have borrowed this formerly-global mm.
-  * Mark it private before draining lazy CPUs so no new borrower can enter.
-  * This is cold publication work, never an ordinary call-path test. */
- if (next && !old) {
-  WRITE_ONCE(mm->context.ptview, next);
+ /* ... A rebind also rewrites the root slots a previous binding installed, so a
+  * CPU still walking this mm lazily would reach the tables this call is about
+  * to replace and free; drain it in both cases. */
+ if (next) {
+  if (!old) WRITE_ONCE(mm->context.ptview, next);
    on_each_cpu_mask(mm_cpumask(mm), evict_lazy_borrower, mm, true);
  }
```

The write of `mm->context.ptview` stays first-bind-only: a rebind must not
advertise `next` before its root slots are installed.

The first version of this patch drained only when `next` was set, which still
left the **unbind** (`view` NULL, `old` set) free-running into the same window.
Case 3's rollback phase performs exactly that unbind, so the fixed version
drains whenever a binding is installed *or* freed: `if (old || next)`. The
kernel branch `ptview-lazy-drain-20261125` keeps the narrower `if (next)`; the
component version below is the complete fix.

## Evidence that the frozen image really lacks the drain

The running image is built from the pinned submodule commit `c6426300d832`. In
that build, `ebpfos_ptview_bind` at `ffffffff813eb550` contains exactly **one**
`on_each_cpu_cond_mask` call (`0xffffffff813ebaac`), which is the
`next && !old` one. So the defect is in the image under test, not only in
today's source.

## The fixed version, as one component version

`../../../../tools/eval/composition/realtime_prepare.py` splices the three changed definitions into a flat copy
of `kernel/ebpfos/ptview.c` and compiles it through the existing producer (the
same splice-and-overlay path as `experiments/usecases/mballoc-policy-20261124`).
`component/publish.py` makes the package that image-link publishes: the loop
candidate's 1,026 entries plus these three, so the fixed definitions go in
first in the same run.

| object | function | `on_each_cpu_cond_mask` calls | meaning |
|---|---|---|---|
| object-0 | ebpfos_ptview_bind | 1 | the single merged `if (next)` drain, for first bind and rebind |
| object-1 | free_mapping | 0 | unchanged |
| object-2 | ebpfos_ptview_mm_free | 1 | new drain before the teardown free |

Raw: `raw/ptview-drain-20261125/` (component, bound, package,
`loop-with-fix`: 1,029 entries, 1,486 files, no missing file).

## The pinned checkout was briefly off the pin

A source change of the pinned kernel sat in the shared checkout from
2026-11-25 10:02:56 to 10:59:58 UTC (kernel reflog: commit
`d06df76c9`, then `checkout --detach c6426300d8`). It is kept as the kernel
branch `ptview-lazy-drain-20261125`.

What read it: nothing that produces a product. During that window this workstream
**built no image, ran no producer and queued no job**; the only commands were
source reads, the disassembly of `inputs/native.vmlinux` (a file built
2026-11-20) and host `nm`/`objdump`/`gcc -fsyntax-only`. So no image and no
package was compiled from the moved tree. The component version in this
directory was compiled at 11:17 UTC, after the checkout was restored to
c6426300d8, and its `ptview.c` copy is the pin's source with only the three
fixed definitions spliced in.

The superproject `git status` shows the kernel clean at c6426300d8.

## What this means for re-queuing

**Corrected 2026-11-25 16:20 UTC: the answer is neither a rebuild nor a
single-bind rerun. The fix is published as a component version and takes
effect, and the same fault still occurs, so it is a kernel change in a
function this image runs natively on the path that binds the view.**

The three fixed definitions were compiled as one component version
(`raw/ptview-drain-20261125/loop-with-fix`, 1,029 rows) and published with
the loop package in the same run — `linked 517` (514 + 3) on three
occasions, jobs 1679 (Native r9), 1681 (Native r10) and 1682 (AoT r10). All
three still fault in `__rmqueue_pcplist` under `copy_table`:

| run | crash frame under `copy_table` |
|---|---|
| 1679, 1681 (Native) | `ebpfos_ptview_bind+0x1ea`, a direct call from `ebpfos_rule_bind_view` |
| 1682 (AoT) | `.__bpf_native_ebpfos_ptview_bind_1_1+0x161` — the loaded replacement body itself |

The AoT frame is the stronger fact: there the fixed body **did** execute, and
the fault occurred anyway, at `+0x9d1` in `__rmqueue_pcplist` instead of
`+0x7eb`. So adding the drain does not remove the fault even when it runs;
the freelist is already poisoned when the bind allocates its page-table
copies, which points at a *free* of pages a lazy borrower may still walk (the
detach path frees them) rather than only at the rebind the patch names. On
the Native runs the same conclusion is reached from the other side: the mm
that faults is the one whose first resolve installs the view, so an entry
replacement cannot cover that call, and the image's own body runs.

Every ROS 2 qualification failed here — 1637, 1639, 1640-00, r3, r9 and the
r10 pair — so no re-run on this image moves the number. The source fix stays
on kernel branch `ptview-lazy-drain-20261125`, in the complete `old || next`
form (drain on install and on teardown); it takes effect only in a rebuilt
kernel, which stays forbidden.

The arm this image does support is the global publication, and USECASE runs
it (jobs 1704 Native / 1705 AoT, `--loop-mode shared`; see
`case3-global-arm.md`). Entry-level evidence for why no *scoped* subset can
avoid the view is in `case3-view-entries.md`: 857 of the package's 1,026
entries create a view page and zero bind a `sys_call_table` slot.

## Limits

- These numbers ran the fix; they do not prove the fix incomplete in a rebuilt
  kernel. What they prove is that a component version cannot deliver it here.
- `pipeline_bugs 150` in the same boots is the loader's own counter and does
  not block loading (1,605 definitions got that far); it is not this fault.
- No other `free_mapping` caller looks unguarded: `ebpfos_ptview_mm_free`
  restores the root before freeing, and the error path frees a binding that was
  never published.