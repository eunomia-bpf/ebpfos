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

`component/prepare.py` splices the three changed definitions into a flat copy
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

What read it: nothing that produces a product. During that window this lane
**built no image, ran no producer and queued no job**; the only commands were
source reads, the disassembly of `inputs/native.vmlinux` (a file built
2026-11-20) and host `nm`/`objdump`/`gcc -fsyntax-only`. So no image and no
package was compiled from the moved tree. The component version in this
directory was compiled at 11:17 UTC, after the checkout was restored to
c6426300d8, and its `ptview.c` copy is the pin's source with only the three
fixed definitions spliced in.

The superproject `git status` shows the kernel clean at c6426300d8.

## What this means for re-queuing

The patch is a kernel change, and the kernel is pinned, so re-queuing the
qualification from a fixed kernel needs a submodule commit plus an image build —
not a job parameter. Two options, in order of cost:

1. **Rebuild once** with this patch, then re-run 1637/1639 and 1640. This is
   the only path that can produce case 3's numbers.
2. If a rebuild is not authorised now, re-run the qualification on a *single*
   bind (no selection change after the first) to confirm the first-bind path is
   clean, which separates "rebind-only" from "any bind" without a rebuild.

## Limits

- The patch is a hypothesis backed by the code path, the two-bind serial and
  the disassembly; it has not been run, because running it needs a build.
- `pipeline_bugs 150` in the same boots is the loader's own counter and does
  not block loading (1,605 definitions got that far); it is not this fault.
- No other `free_mapping` caller looks unguarded: `ebpfos_ptview_mm_free`
  restores the root before freeing, and the error path frees a binding that was
  never published.