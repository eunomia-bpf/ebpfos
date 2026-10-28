# Resolved inodes retained unrelated operations maps

The [inode component controls and CSVs](../../experiments/rt-linking/component-inode-20261028/analysis.md)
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
