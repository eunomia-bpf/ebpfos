# Unit initializer witnesses, October 14

| Group / generic rule | Size | Newly compiled | Newly admitted | Differential test |
|---|---:|---:|---:|---|
| Native function-address initializer: preserve metadata-only objects as non-emitting source witnesses during function extraction | 5 BusyBox roots + 1 support body | 1 | 0 | Not run; KVM load stops before verification |
| Live, retained, assembly-visible, weak and unmarked objects keep their data obligations; later LLVM uses restore original storage linkage | 8 controls | — | — | Host compiler controls pass; 194 existing initializer assertions pass |

The complete initializer group from WK `112157Z` was replayed with its frozen
`53fbc6b67172` compiler and matching native boundary. Only extraction and source
witness handling change. `perf_event_namespaces` compiles after its unused
`mntns_operations` definition becomes an initializer witness. The other five
native inputs have byte-identical IR hashes and retain their original failures.
The extraction change alone produces this compilation gain; the native-address
collector also ignores unused, explicitly marked, non-emitting witnesses.
Live initializers still require materialized function addresses.

One real KVM load used WK's image `a73b8f5c94b9`, four CPUs and 4,096 MiB.
Libbpf cannot find BTF for `__ebpfos_callback_123`; no verifier instructions or
function executions occurred. Its three actual source dependencies compile,
but linking their lowered units stops at the `do_no_restart_syscall` ABI.
WK's source linking alternative stops in native marking at the existing
`__dequeue_signal` source/BTF ABI mismatch. Neither check establishes admission.

Priority remains the unresolved indirect-call group (121 of the 126 SC root
compile failures). The leading mmap-lock iterators each block 194 BusyBox
paths in WK's completed `112157Z` result. Their missing writer/prototype evidence
remains open; the earlier complete iterator-group check established no target-set
closure. No SC regression is recorded in this checkpoint. WK alone owns the
next full barrier table and closure-complete count; this step claims no full-run
or admission delta.

[Key CSV](UNIT-INITIALIZER-WITNESSES-20261014.csv).
Raw: `results/sc-unit-initializer-witnesses-20261014/`, including KVM triplets,
`load-results.json.gz`, `source-closure/native.gz` and `scoped-evidence.tar.gz`.
The archive retains recipes, six scoped inputs/results, exact input/compiler
identities, controls and dependency diagnostics. Canonical artifacts are read in
place; the retired prepared derivative was recovered from its exact P9 blob
`deb0f0956fe90c99…`, held in a memory file descriptor.
