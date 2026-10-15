# Three typed operation entries pass; lookup cost dominates

`results/proto-btf-file-dispatch-20261015-10/` contains the final separate
native/compiled KVM pair, matching original ramfs directory callback results
and source positions in all 96 cases. Another 288 calls reject wrong-type,
interior or NULL targets with -EPROTOTYPE and unchanged position/cursor.
`report.py` checks every row; adjacent CSVs retain the exact original VFS
source-call signatures and all case results. The preceding successful pair
`-09` matches the same counts; `-10` makes narrow source inspection part of
the runner so report replay consumes no undocumented preparation.

The resident experimental L1 module reuses SC's frozen guard and keeps all
its checks. Each BPF entry retains typed kfunc arguments, an acquired real
file reference, NULL handling, sleepable context and release. The caller
passes actual `simple_dir_operations.read/llseek/fsync` pointers to entries
with source-shaped arguments and an extra scalar target. The guard resolves
same-image FUNC/FUNC_PROTO descriptions and compares against an internal
prototype witness before a native call. Its callable-entry list contains
three genuine exported C-ABI definitions from this GCC-built image. Adding
those entries fixes setup; removing that safety check was not a fix.

The compiled caller verifies in 86 processed instructions under the unchanged
1,000,000 limit. The log retains referenced file registers and their release.
Native callback bodies are outside this proof. The prototype compiles call
regions and measures three actual callbacks, not full `vfs_read/vfs_llseek/
vfs_fsync_range` bodies or arbitrary BPF target invocation. Original field
reads occur in a fixture getter. All file positions and cursor-presence
predicates are observed; full internal object effects are not compared.

Dispatch medians are 4.546/4.555/4.538 ms versus native 40/70/50 ns. The entry scans
all image FUNC records for target and witness on each call. Timers exclude
fixture acquisition, pointer lookup and transport; included BTF scan work
makes this a representation/cost result, not a VFS speedup. An immutable
function/prototype index would be a separate measured question.

Attempts 01–08 retain host name/initcall collisions, the removed trust flag,
missing BTF_KFUNCS set registration flag, libbpf FWD/STRUCT mismatch and the
absent callable-entry catalog. No refused registration/load is counted as
execution. The final caller uses a nominal opaque STRUCT handle and never
accesses file fields; the actual live type/reference comes from the native
acquire kfunc. SC's source remains untouched and its raw snapshot is retained.

Both final guests use existing Linux 7.1.8-00269-gb809cfaaf37b-dirty #63,
GCC 13.3.0/binutils 2.42, image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
BPF is LLVM 18.1.3/v3. Current WK has a different image. Kernel headers at
948cc21f660593c0bd5fa60208f1737f439d3089 build only the experiment module;
the verifier/image are not rebuilt. Canonical IR/BTF/images stay in place,
raw is compressed and temporary work is removed. Arbitrary compiled target
publication, source caller admission and complete memory/side-effect/context
contracts remain open; no WK admission gain is established.
