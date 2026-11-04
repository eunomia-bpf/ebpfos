# The empty marker does not reset an rb_node

One native Linux KVM run completed 732 private-tree cases with zero failures.
Erase/replacement preserve the victim's fields; clearing changes only its
parent/color membership marker. This answers a field-phase question for U's
strict store model, without implementing that model or compiling any BPF.

## Smallest setup and observed phases

`probe.c` uses unchanged Linux `rb_insert_color`, `rb_erase`, `rb_replace_node`,
`rb_next` and `rb_prev`, plus the actual frozen header's `rb_link_node`,
`RB_EMPTY_NODE`, `RB_CLEAR_NODE` and `rb_parent`. Seven sizes (1, 2, 3, 7, 15,
31, 63), three insertion orders and both removal operations cover every victim:
6 × (1 + 2 + 3 + 7 + 15 + 31 + 63) = 732 cases. Each case gets newly zeroed
private storage, builds a tree, removes a selected node, clears it and reuses
it through the source insertion sequence. Replacement uses one extra live
node with the victim's key, then erases that replacement before reinsertion.

All nodes remain allocated throughout the case. There is one owner, no RCU,
concurrent reader, publication into another subsystem, retirement or freed
pointee. The module observes pointer identities as private array indices,
NULL as -1 and any unknown address as -2. It never follows an unknown address.
It does not call the in-order walker on an uncleared detached victim.

| Phase | Empty marker | Masked parent | Child fields |
| --- | --- | --- | --- |
| Zeroed allocation | False in 732/732 | NULL | Both NULL |
| Linked | False in 732/732 | NULL for 42 selected roots; a parent otherwise | Actual tree children, including NULL leaves |
| Detached by erase/replace | False in 732/732 | Original value retained | Original values retained |
| `RB_CLEAR_NODE` | True in 732/732 | Self, not a tree parent | Unchanged; at least one non-NULL in 348/732 |
| Immediately after `rb_link_node` on reuse | False in 732/732 | New insertion parent; NULL in six empty trees | Both NULL in 732/732 |
| After insertion/rebalancing | False in 732/732 | Current parent, including NULL roots | Current tree children |

The parent/color word equals its original value after detachment in all 732
cases, and both original child identities remain equal. In all 366 replacement
cases the new node copies the original parent/color and children; the old
node retains the same fields. Clearing sets the parent's encoded word to the
old node's own address, leaving child identities unchanged. Of the 348 cases
retaining children after clear, 342 retain two and six retain one. All other
384 have two NULL children. These are cases, not distinct kernel fields.

Both `rb_next` and `rb_prev` return NULL for all cleared victims, even those
retaining children: their source first tests the self marker. `rb_link_node`
then overwrites the parent/color word and clears both children before color
fixup. Rebalancing may establish new children later. No zeroed or detached
victim reports empty before the explicit clear. Thus false `RB_EMPTY_NODE`
is not evidence that a node is reachable from a root, and true is not evidence
of NULL child fields. A marker written into a linked node is not tested here.

## Validation and what it teaches

At initial construction, after removal, after clear and after reuse, an
independent bounded graph inspection checks the exact expected set of node
identities, key order, parent/child consistency, black root, no red/red edge,
and equal black height. It only follows private known identities and rejects
cycles. After the graph passes, Linux's own in-order walker checks the sorted
sequence and count. All four inspections in all 732 cases pass: 2,928 checks.
Module load and unload return zero; no warning, BUG or Oops appears.

The six operation/order groups each contain 122 cases. Each group has 58
cleared nodes retaining children, 57 retaining two, seven selected NULL-root
parents and one NULL parent at the reuse link. The identical group counts do
not imply that all insertion orders have identical topology; `cases.csv`
retains the individual pointer identities, colors and restored states.

A construction/publication model must follow actual field writes. Detachment
does not create a fresh record, and `RB_CLEAR_NODE` is a marker operation rather
than a child initializer. `rb_link_node` initializes child fields to NULL,
which itself excludes a permanent non-null child annotation. Linked roots
also legitimately have NULL masked parents, while cleared nodes use self.
`__rb_parent_color` is an integer encoding, not an ordinary pointer field.
Neither a nonzero encoding nor marker state supplies a typed live tree parent.

All retained child addresses here name live allocations; their presence
supplies no ownership or reader exclusion proof. Validating the remaining
tree establishes its current backlinks, not continued traversal semantics
for the detached node. U owns inference, checked annotations and the store
rule. This native result adds no universal writer fact, BPF admission, compiler
transformation, machine-state result, timing claim or WK gain. It extends the
[earlier linked-field study](../../../../../archive/experiments/proto/archive/typed-memory/list-tree-writer-phases/README.md) with reuse
states and keeps the [RCU unlinked-list warning](../../../../../archive/experiments/proto/archive/typed-memory/rcu-unlinked-node-phases/README.md)
separate from this exclusively owned tree setup.

## Execution and retained raw

Raw root: `results/proto-rb-node-reuse-phases-20261011/`.
Initial `module-build.log.gz` records make rc 2, before any guest: local name
`current` expanded to Linux's `get_current()` macro. The original source,
runner, Makefile and `initial-work.tar.gz` retain that attempt. Renaming only
the private membership mask to `live_mask` repairs the build; Linux headers
and helpers remain unchanged. This recurs in the existing Linux macro lesson.

`corrected/` contains the completed build and one real KVM guest:
`native-command.json.gz`, `native-serial.log.gz`, `native-output.tar.gz`,
`native/kernel.log.gz`, module source/binary, compiler logs and disassembly.
The guest is Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built 2026-10-03 23:25:12 UTC, GCC 13.3.0/Binutils 2.42. This is the existing
native test image, not the canonical stock-admission image. It runs with
`-enable-kvm`, one vCPU and 1,024 MiB. Image and prepared native build outputs
are read in place; the frozen b809cfaaf37b header archive supplies the module
source context. `frozen-rbtree.h.gz` and `frozen-rbtree_types.h.gz` retain the
actual helper definitions used. No product or kernel source is changed.

The diagnostic `log_buf_len=4M` retains the 454,272-byte kernel log with all
732 rows, beyond the image's default 256 KiB buffer. This is printk storage,
not a verifier-budget change. Five adjacent CSV extracts total 134,060 bytes,
each below 1 MB: every case, six grouped counts, summary, guest identity and
both attempt stages. All run directories created by this prototype are
covered by this analysis and those extracts. Only byte-matched scratch is
retired after analysis and CSVs are committed and pushed; compressed raw
remains retained. Zero BPF loads/executions and no whole-image batch.
