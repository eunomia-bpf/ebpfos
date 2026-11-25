# Which loop entries create a per-task page-table view

Question the re-queuing decision turned on: can the loop package be published
per scope *without* the per-task view, so `ebpfos_ptview_bind` is never
called? Measured on the real package, not inferred.

Inputs: `raw/final-real-components/loop/candidate/{image.tsv,entries.json}`
(1,026 entries) and `inputs/native.vmlinux` (the pinned image's own symbol
table and the bytes of `sys_call_table` at `ffffffff81a28380`).

## Classification

Per entry: `text_target` (a bindable text entry), `operations_bindings`
(pointer writes into an operations table), and whether its native address is
a slot value in `sys_call_table` (read from the image, 369 distinct
non-zero slots of the 472-slot table).

| class | entries | sorts |
|---|---|---|
| `text` | 518 | private text page at the entry |
| `operations` | 339 | private page at the operations table's pointer field |
| no text target, no operations | 169 | table-only plan rows, not linked |

Per entry in `loop-view-classes.csv` (1,026 rows).

**Every one of the 857 linked entries creates a view page change; 169 plan
rows are table-only and publish nothing. Zero loop entries sit in
`sys_call_table`** (`__x64_sys_nice` at `ffffffff812a3fd0` and
`__x64_sys_stime` at `ffffffff812dbed0` are the only `__x64_sys_*` entries
and neither address is a slot value; the table holds different
`__x64_sys_*` bodies such as `__x64_sys_pause` at slot 34).

`ebpfos_rule_bind_view` (`kernel/kernel/ebpfos/kernel_rule.c:223`)
composes the selected versions' views and binds them. A version's view exists
whenever `rule_prepare_view` collected at least one change, from
`bpf_operations_visit_changes` (operations) or
`ebpfos_rule_task_visit_changes` (text). Both of this package's linked
classes feed those two visitors, so **no subset of the loop package that
still links a function is view-free**. The only view-free subset (the 169
table-only rows) links nothing.

Consequence: the "keep the scheduler and timer internals, drop the system-call
entry points" form is not available for this package. The scheduler/timer
internals *are* the text class, and the text class is what makes a view.

## Why the fixed version cannot take effect here

The three fixed definitions were published as component version
`raw/ptview-drain-20261125/loop-with-fix` (1,029 rows) and bound in the same
run (`linked 517` = 514 + 3) on three occasions:

| run | job | image | crash frame under `copy_table` |
|---|---|---|---|
| r9 | 1679 | Native | `ebpfos_ptview_bind+0x1ea` |
| r10 | 1681 | Native | `ebpfos_ptview_bind+0x1ea` |
| r10 | 1682 | AOT | `.__bpf_native_ebpfos_ptview_bind_1_1+0x161` |

Native frames are the image's own body, entered from `ebpfos_rule_bind_view`
by a direct call. A replaced entry only takes effect for an mm that already
has the view bound, and the very call that binds it runs before its own
patch is in force for that mm: on a fresh mm the first resolve necessarily
executes the image's body. The replaced body is reachable only from a later
rebind.

The AOT r10 frame shows the opposite direction and is the stronger
observation: there the loaded fixed body **did** run
(`.__bpf_native_ebpfos_ptview_bind_1_1`, a native-compiled replacement) and
the same `__rmqueue_pcplist` fault still occurred, at a different offset in
the same function (`+0x9d1` vs `+0x7eb`). So on this image the drain that
the component version adds does not remove the fault even when it executes:
the allocator's free list is already poisoned when the bind allocates its
page-table copies, which points at a *free* of page-table pages still
walked by a lazy borrower (the unbind at detach frees while other CPUs may
borrow), not only at the rebind path the patch names.

Both facts agree on the delivery question: **the fix is a kernel change in
`kernel/ebpfos/ptview.c`, and this image runs those functions outside the
set a component version can reliably replace for the mm that binds it. It
takes effect only with a rebuild**, which stays forbidden. The source fix is
kept on kernel branch `ptview-lazy-drain-20261125` (the complete `old || next`
form, which drains on install *and* on teardown).

## What this leaves for case 3

- The scoped arm (process tree or cgroup rule, `--process-tree` /
  `--cgroup`) needs a view and fails in this image: 5 reproductions in the
  original cohort (1619, 1620, 1637, 1639, 1640-00) plus r3–r10, all
  `__rmqueue_pcplist` under `copy_table`.
- The form this image supports without a view is **global text publication**
  (`--loop-mode shared`: `rt_entry_objects_link`, a text poke at the entries
  through the existing quiescent-point mechanism, no page-table copy, no
  `ebpfos_ptview_bind`). It is the scope the ext4, case 1 and case 2 runs
  used, and none of those crashed.
- Limit to record: the scoped publication of the scheduler and timer
  entries stays out of case 3 until the view defect is fixed in a rebuilt
  kernel. Case 3's numbers therefore describe a globally published loop, and
  scoped-versus-shared remains open.
## The form this image supports

`--loop-mode shared` (`bound_loop_command` with no `--process-tree` and no
`--cgroup`) takes the loader's `else` branch: `rt_entry_objects_link`, a
text poke at the entries. No rule is resolved, so no decision has a view and
`ebpfos_ptview_bind` is never entered; it is the same global text
publication that the ext4, case 1 and case 2 runs use, and none of those
faulted. `workloads` and `process` modes both create a cgroup or
process-tree rule, and a rule always carries a view for this package.

Pre-run check for the shared arm, made on the two inputs:

- plan: `raw/final-real-components/loop/candidate/image.tsv`, 1,026 rows,
  no `view-` object (`grep -c '^view-' image.tsv` = 0);
- command: no `--process-tree` and no `--cgroup`, so `image-link` cannot
  enter `rt_process_rule_create` / `rt_cgroup_rule_create` and hence cannot
  reach `ebpfos_rule_bind_view`.

The 40-arm cohort (`--compare-loop-scopes`) alternates `workloads` and
`process`, i.e. two rule scopes, so it needs a view in both arms and cannot
run on this image. The timed form available is the 20-arm alternating
Native/AOT cohort of `ros2-pairs` in shared mode.

## Cross-reference

USECASE owns case 3's runs from 17:50 (`case3-global-arm.md`, jobs 1704
Native / 1705 AoT, `--loop-mode shared`). This file adds the entry-level
fact those runs rest on: the loop package has no view-free *scoped* subset,
because 857 of its 1,026 entries are `text` or `operations` and each creates
a view page, so any rule resolves a view; and zero entries bind a
`sys_call_table` slot, so "drop the system-call entries" removes no view.
