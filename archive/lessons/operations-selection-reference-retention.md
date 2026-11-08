# Resolved inodes retained unrelated operations maps

The [inode component controls and CSVs](../archive/experiments/rt-linking/component-inode-20261028/analysis.md)
pass all 58 behavior checks while module unload fails after 101 attempts.
The filesystem unmounts, but six module references remain. An unrelated output
inode is deliberately kept alive, so successful selection cannot hide lifetime
cleanup behind guest shutdown.

Inode allocation snapshots complete selection sets before the final operations
table is known. Resolution kept those sets even when their tables did not
match. Such unrelated inodes unnecessarily retained the component's maps,
programs and source module. Keep a reference to the matching map, then release
the temporary sets under the existing publication lock. Retain that map until
inode destruction; an unresolved allocation failure still releases its sets.

The repaired real KVM run preserves all 58 checks and 46 observed JIT calls,
then unloads on the second recorded attempt while the unrelated inode remains
alive. Existing selected inodes retain their methods through update, detach,
reopen and unpin. This adds creation-time reference work and no method check.
The trade-off is to retain the selected map precisely, preserving old objects
without pinning every map in their creator's selection. These bounded controls
do not establish arbitrary Linux component ownership or shared-type safety.

The [file-open binding controls and CSVs](../archive/experiments/rt-linking/component-open-20261028/analysis.md)
find another creation-time failure: resolving a file table only after its
`.open` callback ignores the selected callback, and failed opens never reach
resolution. Resolve before the initial callback and after `replace_fops`
before delegation. If a callback changes the table, retain the replacement
map and release the previous selection through existing stack-checked code
retirement. The paired KVM control changes zero to five effective selections,
with four observed JIT calls, and unload succeeds after failed and successful
opens. A diagnostic with the old module still fails delegation: modules
containing the inline `replace_fops` need rebuilding. File and inode
regressions retain 53/58 checks and 40/46 JIT calls. Direct `f_op` assignments
outside these hooks remain outside this repair; these scalar controls add no
Linux-source verifier admission or complete component safety proof.

The [L7 handle controls](../../experiments/v-linking/l7/analysis.md) find a
different lifetime error in their Native shared-socket fixture. All binding,
I/O and rollback controls succeed, but module removal cannot finish: its
permanent `sk_alloc` anchor acquired its own module through `proto.owner`,
while releasing that anchor required module exit. The private anchor now
belongs to module lifetime without that self-reference. Each external socket
handle still pins `proto_ops.owner`, and module exit frees the final anchor
before unregistering the protocol. The subsequent KVM run also unloads the
module. Keep internal ownership distinct from external code leases; removing
the latter to make unload succeed would permit calls into retired code.
