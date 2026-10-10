# A pipe-buffer move changes binding ownership without get or release

The [native KVM prototype](../../experiments/proto/splice-operations-transfer/README.md)
used real pipe-to-pipe `splice` with counting tables that delegate to Linux's
original methods. All 24 whole-buffer moves emptied the source and retained
its page, flags and old operations at the destination without entering get
or release. All 48 partial transfers entered get once, left a source suffix
and cleared the destination merge flag while copying the stored binding.

After source-only handling, source drains/closure, native `synchronize_rcu`
and a 3 ms hold, all 36 destinations still entered old methods: 60 confirm
and 36 release entries. The 12 whole-buffer cases did this without any get
entry announcing the earlier change of queue. The 36 controls that edited
the destination explicitly entered new methods instead. All byte histories
matched: 98,880 bytes and 144 EOFs. All method tables stayed resident.

This adds a transfer obligation to the
[copied-descendant observation](px1-tee-descendant-retirement.md). Watching
reference acquisition/release alone misses a whole-buffer move: the source
buffer disappears while its binding is stored in a different queue. Effect
ownership and rebinding must follow moves as well as copies. A split also
leaves two independent stored targets, so rebinding a remaining source
cannot update the transferred prefix. Grace periods do not change them.

[Analysis and adjacent CSV](../../experiments/proto/splice-operations-transfer/analysis.md)
cover both `results/px1-splice-operations-transfer-20261010a/` (client build
failure, no guest) and `results/px1-splice-operations-transfer-20261010b/`
(72 passing KVM cases), with compressed raw retained. Edits had no concurrent
pipe users; no compiled eBPF replacement, concurrent publication or old-code
unloading is demonstrated. The safety obligations remain in
[the design](../design.md).
