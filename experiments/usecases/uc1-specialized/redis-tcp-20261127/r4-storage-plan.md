# Fourth source version: kernel-owned map records

1943 reached real BPF_PROG_LOAD, then rejected send/close when a raw connection
tree pointer was loaded from the array-map value as scalar. Receive also
rejected an untrusted pointer in the expanded original receive body. This
source version removes that storage representation; it does not assert new
pointer contracts or change the frozen compiler/verifier.

The small shared ARRAY value contains only initialization state, the existing
kernel mutex and scalar epoch/writer/disabled fields. Standard SK_STORAGE
holds each socket's connection state, automatically initialized/owned by the
kernel socket-storage mechanism. Requests are an inline 64-slot circular FIFO,
not allocated nodes with pointer links. Explicit close cleanup deletes the
socket-storage entry; kernel socket destruction also owns its lifetime.

An ordinary LRU_HASH map stores length-prefixed, binary keys and complete
small Redis reply records by value. No source hash/digest is computed. The
existing kernel map implementation owns lookup, insertion and LRU eviction.
Its maximum entry count derives from the already chosen 64 MiB payload budget
divided by the fixed key/value record sizes; kernel map bookkeeping is extra.
This bound has not been tuned against results. All three declarations use the
standard weak C export and pinning. Actual shared map IDs are still required.

SET invalidation advances the shared epoch, so old cached records cannot hit;
they are reclaimed by ordinary LRU replacement instead of a source tree walk.
GET replies fill only in the current epoch with no outstanding mutation. FIFO
ordering, actual Redis reply learning, unsupported-command/fragment fallback
and the standalone persistent-DB0 premises remain as before. Map values no
longer carry the component's own heap/tree/list pointers. The kernel mutex's
unchanged internal representation remains the kernel's own.

The original static `tcp_recvmsg_locked` callee is declared noinline in this
proposal so it remains an original receive-call boundary instead of expanding
the whole queue walker into the changed caller. No original receive statement,
Native image, BTF input contract or argument prototype is changed. Whether the
existing producer imports or privately emits that callee remains a generated
artifact observation, not an assumed safety proof.

This is a new representation and new C version, with the same three requested
publication roots. Compile with the existing producer into
`raw/redis-tcp-map-records-20261127`, inspect actual products, then obtain the
ordinary/site verdict before any execution. Record every failed stage. The
one authorized five-pair application cohort remains unused; no tuning or
additional performance gate is introduced.

Producer 1944 stopped in the C frontend: spelling `__attribute__((noinline))`
expanded the kernel's `noinline` macro inside an attribute. Named source defect
`noinline-macro-expansion`; no candidate was emitted or loaded. The declaration
is repaired to `static noinline int` using that existing kernel macro. Preserve
1944's request/receipt/full frontend log, then compile this repaired source
once through the producer. The map/queue representation is unchanged by this
syntax repair; it does not justify an application-cohort rerun.

Repaired producer 1945 completed with three entries; normal/site report 1947
completed and rejected all three candidates. Receive: -13, 159 instructions,
trusted_ptr_or_null access. Send/close: -22, 63/64 instructions, at standard
bpf_sk_storage_get#107 (`helper call is not allowed in probe`). The frozen
helper's tracing-allowed callback accepts iterator/raw tracepoint/fentry/exit/
session contexts, not this component extension context. No program type or
verifier rule is changed, and no opaque Native wrapper replaces that helper.
The three image controls still verify; site rejects each candidate. Full
logs/maps remain in `sites-1947/`. No candidate executed or was timed.
