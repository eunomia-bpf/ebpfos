# Readable forward links after RCU unlinking

Raw run: `results/proto-rcu-unlinked-node-phases-20261011/`. One real KVM
guest, `qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024`, runs the
native module. The retained image reports Linux
7.1.8-00269-gb809cfaaf37b-dirty #63, GCC 13.3.0 / binutils 2.42. Its actual
version, image path and hash are in `guest.csv`. The image is read in place;
no canonical IR, BTF or image is copied. No BPF program is loaded or executed.
The dirty image is a native diagnostic carrier, not a new stock-verifier run.

## The missing phase question

The [earlier list/tree writer study](../list-tree-writer-phases/analysis.md)
measured sorting, deletion, hlist termination and tree children sequentially,
and retained incomplete all-writer coverage. It established no permanent
non-null fact for the seven pointer fields. This experiment does not repeat
that census or claim to complete it. It asks whether a detached node can be
treated as fresh/exclusive merely because new traversal no longer finds it.

The actual native Linux `rculist.h` helpers distinguish old and new readers:
deletion or replacement updates the published predecessor, preserves the old
forward link, and poisons the old `list_head.prev` or `hlist_node.pprev`.
Their source is compiled through the frozen native header archive
`results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz`.
The exact headers used here are also compressed as `rculist.h.gz`, `list.h.gz`
and `poison.h.gz`. Host building/disassembly are diagnostics; the following
pointer observations and callback outcomes are from the guest.

## Controlled reader and updater

Each case owns a private head and four nodes. The initial published chain
has node IDs `0 → 1 → 2`. Node 3 is an unused replacement. A kernel thread
bound to CPU 0 disables preemption, enters `rcu_read_lock`, obtains node 1
through the published forward links, and acknowledges that it has retained
the node. It then waits without sleeping while the module-insertion task,
pinned to CPU 2, performs the update. There is only one updater, satisfying
the helpers' updater-serialization requirement.

The update is deletion or replacement, for either circular lists or hlists.
In half the cases it retains the old links. In the negative-control half it
immediately calls `INIT_LIST_HEAD` or `INIT_HLIST_NODE` on old node 1,
deliberately violating the old-reader reuse contract. It only modifies
allocated private objects. The test checks address identity before following
a pointer, limits each snapshot to three/four positions, and never follows
poison or an unknown address. These are diagnostic safeguards for the wrong
policy, not inserted source checks or a verifier-admission technique.

The updater queues an actual `call_rcu` callback, observes the new published
chain inside its own RCU read section, and lets the retained reader observe
the old chain and backward field. The old reader remains locked during an
additional 5 ms observation window. The updater snapshots callback completion,
then requests release. The reader checks its CPU/preempt count, unlocks and
exits. The updater joins it and waits for the callback. The callback records
the release-request state and signals completion; it **does not free the
node**. After both join and callback, the updater reconstructs old node 1 and
checks its self/NULL links. Allocation stays live until all this completes.

## Results

Eight repetitions of two list kinds × two operations × two policies produce
64 cases. `cases.csv` retains every observation; `matrix.csv` groups the
eight combinations. The held chain starts at the saved old node, not at the
current head:

| Kind / operation | Newly published chain | Held reader, links retained | Held reader, early reset |
|---|---|---|---|
| List delete | 0, 2, head | 1, 2, head | 1, 1, 1 |
| List replace | 0, 3, 2, head | 1, 2, head | 1, 1, 1 |
| Hlist delete | 0, 2, NULL | 1, 2, NULL | 1, NULL, NULL |
| Hlist replace | 0, 3, 2, NULL | 1, 2, NULL | 1, NULL, NULL |

Every retained-link case reaches node 2, 32/32. All 32 early-reset cases lose
that tail. The list snapshots demonstrate self-looping for the three observed
positions, not an executed unbounded traversal. The hlist snapshots terminate
at NULL before visiting node 2. New readers have the expected topology under
both policies: checking only the newly published head would miss the damage
to the old reader.

All 32 retained-link cases observe `LIST_POISON2` in the old backward field:
`list_head.prev` or `hlist_node.pprev`. The forward link to the live tail is
still readable under the reader's RCU scope. Early reset instead makes both
old list fields self-links in sixteen cases, or both old hlist fields NULL
in sixteen cases. After callback and join, all 64 reconstruction checks find
the appropriate self-links or NULL links.

The callback-completed flag is zero at every held-reader snapshot. All 64
callbacks later complete, with release-request state 2. That value records
the updater's release request, not a timestamp for the reader's exact unlock;
the callback uses actual Linux RCU grace-period handling. The test measures
these bounded ordering observations, not all possible grace-period histories,
freeing behavior, or a grace-period latency distribution. The 5 ms pause is
an observation window, not a timing sample.

All reader snapshots report CPU 0 and preempt count 1, with unchanged context
on exit. All updater snapshots report CPU 2. Module insertion, removal,
reader joins and affinity restoration return zero; all unexpected-failure
counters are zero. Negative-control traversal changes are the expected
results, rather than concealed test failures. `summary.csv` records 32
retained tails, 32 lost tails in the early-reset control, 64 completed
callbacks, zero callbacks observed while held, and zero BPF loads/executions.

## What the result constrains

Published membership, forward readability and reconstruction authority are
different facts. Linux intentionally keeps a forward link usable for readers
that retained the removed node, while a backward link may already be invalid
poison. A nonzero backward value establishes no live pointee; unlinking grants
neither immediate reuse nor an exclusive construction phase. The replacement
cases add the same constraint: publishing node 3 does not remove the old
reader's reference to node 1 or make its forward field free to reset.

For U's model, the observed old node is **unlinked but still readable**, before
becoming reconstructible after reader retirement. Any checked phase transition
must preserve that interval and its field-specific obligations. Construction
cannot be inferred from absence in the new chain, and a blanket non-null
annotation cannot turn poison into a pointer. These are measured constraints
on the source model, not a selected verifier representation or a new policy.
U owns the decision.

This experiment covers forward traversal of `list_del_rcu`,
`list_replace_rcu`, `hlist_del_rcu` and `hlist_replace_rcu` only. It does not
test bidirectional RCU primitives, rbtree concurrency, arbitrary overlapping
updaters, callback freeing/reuse, BTF ownership inference, all canonical
writers or a compiler transformation. CPU pinning and live private allocation
do not prove general object lifetime. No annotation, source guard, verifier
change, whole-image admission gain or compiled-kernel execution is claimed.

## Evidence retention

The raw path contains compressed source/header snapshots, compiler/build and
disassembly logs, module binary, native configuration/compiler header, guest
command, serial stream and complete output archive. `native/kernel.log.gz`
is the source of the CSV observations. There is one successful guest and no
discarded failed build or run. The expected out-of-tree module taint is
recorded; the captured log has no warning, Oops, BUG or watchdog failure.

The four adjacent CSVs total 11,926 bytes. `work.tar.gz` and
`publication-work.tar.gz` retain only this prototype's scratch and symlinks,
without following links to shared images. Redundant scratch is deleted only
after this analysis and its extracts are pushed; compressed raw remains.
